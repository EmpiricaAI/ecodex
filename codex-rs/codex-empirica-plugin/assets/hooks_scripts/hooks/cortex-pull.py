#!/usr/bin/env python3
"""SessionStart: pull the org's skills and prompt layers from Cortex, read-only.

ecodex-owned, not vendored from empirica: `scripts/setup-codex.py` leaves files empirica does not
carry untouched. Needs empirica core 1.19.0 or newer (`empirica skill-fetch --cortex`); with an
older or missing core, or when signed out of Cortex, it does nothing and the session starts as
before.

What it does, per David's rulings of 2026-12-15:
  * Prompt layers (the org, cortex and crm layers Cortex serves this seat) are ADDED to the session
    context after ecodex's own prompt, never replacing it. A layer is re-fetched only when its
    sha256 in Cortex's catalogue changes, and a fetched layer whose content does not hash to the
    catalogue's sha256 is rejected.
  * Org skills install in their own directory, `$CODEX_HOME/skills/cortex-org/<name>/SKILL.md`,
    never beside the person's own skills. A skill whose name a bundled ecodex skill already has
    is skipped: the bundled one wins. If the bundled list cannot be found, no skill is installed,
    because the rule cannot be honoured. Cortex gives no version for a skill, so skills refresh
    at most once per TTL (12 hours; `ECODEX_CORTEX_SKILL_TTL_SECONDS` overrides it).
  * With Cortex unreachable, signed out or answering badly, the cache answers and the session is
    never blocked. `ECODEX_CORTEX_PULL=off` turns the whole hook off (the layers cost about 1.7k tokens
    a session, which a small local model may not want). Every path exits 0 and prints one JSON object the plugin translates for codex.

The token is core's: this script never reads a credential, it only runs the `empirica` command.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path

HARNESS = "ecodex"
CALL_TIMEOUT_SECONDS = 8
TOTAL_BUDGET_SECONDS = 12
DEFAULT_SKILL_TTL_SECONDS = 12 * 60 * 60
CONTEXT_BUDGET_BYTES = 16000  # about 4,000 tokens; hooks.json raises codex's 2,500-token default to match
SAFE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
ORG_SKILLS_DIR = "cortex-org"


def _home() -> Path:
    return Path(os.path.expanduser("~"))


def _codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME") or (_home() / ".codex"))


def _cache_dir() -> Path:
    override = os.environ.get("ECODEX_CORTEX_CACHE_DIR")
    return Path(override) if override else _home() / ".empirica" / "ecodex-cortex"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _fetch(args: list[str]) -> dict | None:
    """Run `empirica skill-fetch --cortex ...`; the parsed JSON on success, else None."""
    cmd = ["empirica", "skill-fetch", "--cortex", *args, "--output", "json"]
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=CALL_TIMEOUT_SECONDS, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) and data.get("ok") is True else None


def _bundled_skill_names() -> set[str] | None:
    """Names of the skills ecodex bundles, or None when the directory cannot be found."""
    override = os.environ.get("ECODEX_BUNDLED_SKILLS_DIR")
    here = Path(__file__).resolve()
    candidates = [Path(override)] if override else [here.parents[2] / "skills", here.parents[3] / "skills"]
    for directory in candidates:
        try:
            names = {p.name for p in directory.iterdir() if p.is_dir()}
        except OSError:
            continue
        if names:
            return names
    return None


def _layers(catalogue: dict | None, cache: Path) -> list[tuple[str, object, str]]:
    """The (name, version, text) of each prompt layer to add, from Cortex or the cache."""
    layers_dir = cache / "layers"
    order_file = cache / "layers_order.json"
    if catalogue is None:
        names = _read_json(order_file) or []
        entries = [{"name": n} for n in names if isinstance(n, str)]
    else:
        entries = [e for e in catalogue.get("prompts") or [] if isinstance(e, dict)]
    out: list[tuple[str, object, str]] = []
    used: list[str] = []
    for entry in entries:
        name = entry.get("name")
        if not isinstance(name, str) or not SAFE_NAME.match(name):
            continue
        meta = _read_json(layers_dir / f"{name}.json") or {}
        cached_text = None
        try:
            cached_text = (layers_dir / f"{name}.md").read_text(encoding="utf-8")
        except OSError:
            pass
        want = entry.get("sha256")
        if catalogue is not None and (cached_text is None or meta.get("sha256") != want):
            resp = _fetch(["--name", name])
            content = resp.get("content") if resp else None
            if (
                resp
                and resp.get("kind") == "prompt"
                and isinstance(content, str)
                and isinstance(want, str)
                and _sha256(content) == want
            ):
                _write_atomic(layers_dir / f"{name}.md", content)
                _write_atomic(
                    layers_dir / f"{name}.json",
                    json.dumps({"sha256": want, "version": resp.get("version", entry.get("version"))}),
                )
                cached_text, meta = content, {"sha256": want, "version": resp.get("version", entry.get("version"))}
            # a rejected or failed fetch keeps whatever was cached before
        if cached_text:
            out.append((name, meta.get("version", entry.get("version")), cached_text))
            used.append(name)
    if catalogue is not None:
        _write_atomic(order_file, json.dumps(used))
    return out


def _skills(catalogue: dict, cache: Path) -> None:
    bundled = _bundled_skill_names()
    if bundled is None:
        return
    root = _codex_home() / "skills" / ORG_SKILLS_DIR
    wanted = [
        e["name"]
        for e in catalogue.get("skills") or []
        if isinstance(e, dict)
        and isinstance(e.get("name"), str)
        and SAFE_NAME.match(e["name"])
        and e["name"] not in bundled
    ]
    stamp_file = cache / "skills.json"
    stamp = _read_json(stamp_file) or {}
    try:
        ttl = float(os.environ.get("ECODEX_CORTEX_SKILL_TTL_SECONDS", DEFAULT_SKILL_TTL_SECONDS))
    except ValueError:
        ttl = DEFAULT_SKILL_TTL_SECONDS
    fresh = (time.time() - float(stamp.get("fetched_at", 0))) <= ttl
    todo = [n for n in wanted if not (fresh and (root / n / "SKILL.md").exists())]

    def pull(name: str) -> None:
        resp = _fetch(["--name", name])
        content = resp.get("content") if resp else None
        if (
            resp
            and resp.get("kind") == "skill"
            and resp.get("name") == name
            and isinstance(content, str)
            and _sha256(content) == resp.get("sha256")
        ):
            _write_atomic(root / name / "SKILL.md", content)

    if todo:
        pool = ThreadPoolExecutor(max_workers=6)
        try:
            futures = [pool.submit(pull, n) for n in todo]
            wait(futures, timeout=TOTAL_BUDGET_SECONDS)
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
        _write_atomic(stamp_file, json.dumps({"fetched_at": time.time()}))
    # a skill that left the catalogue (or became a bundled name) is removed from our own directory
    if root.is_dir():
        for child in root.iterdir():
            if child.is_dir() and child.name not in wanted:
                for path in sorted(child.rglob("*"), reverse=True):
                    path.unlink() if path.is_file() or path.is_symlink() else path.rmdir()
                child.rmdir()


def _context(layers: list[tuple[str, object, str]]) -> str:
    """The layers as one block, whole layers only, within CONTEXT_BUDGET_BYTES.

    codex shows only a head and tail preview of an over-budget hook context, which would cut a
    layer in half without saying so. A layer that does not fit is left out whole and named.
    """
    if not layers:
        return ""
    head = "## Cortex prompt layers for this seat (added after ecodex's own prompt)"
    parts = [head]
    used = len(head.encode())
    left_out: list[str] = []
    for name, version, text in layers:
        label = f"v{version}" if version is not None else "version unknown"
        block = f"### {name} ({label})\n{text.strip()}"
        size = len(block.encode()) + 2
        if used + size > CONTEXT_BUDGET_BYTES - 200:
            left_out.append(name)
            continue
        parts.append(block)
        used += size
    if left_out:
        parts.append("(not shown, over the context budget: " + ", ".join(left_out) + ")")
    return "\n\n".join(parts) if len(parts) > 1 else ""


def main() -> dict:
    try:
        sys.stdin.read()
    except OSError:
        pass
    if os.environ.get("ECODEX_CORTEX_PULL", "").strip().lower() in ("0", "off", "false", "no"):
        return {"continue": True}
    cache = _cache_dir()
    catalogue = _fetch(["--harness", HARNESS])
    layers = _layers(catalogue, cache)
    if catalogue is not None:
        _skills(catalogue, cache)
    out: dict = {"continue": True}
    context = _context(layers)
    if context:
        out["context"] = context
    return out


if __name__ == "__main__":
    try:
        result = main()
    except Exception:  # noqa: BLE001 — a session start must never fail on this hook
        result = {"continue": True}
    print(json.dumps(result))
    sys.exit(0)
