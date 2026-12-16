#!/usr/bin/env python3
"""setup-codex — empirica → ecodex import + de-Claude pipeline (maintainer tool).

Evolves sync-empirica-assets.sh from a blind copy into a smart, verifying sync:

  1. IMPORT   — per-file diff of ecodex's vendored layer against empirica@<ref>
                (hooks/lib/scripts + agents). Updates drifted files; reports
                empirica-NEW files; never deletes ecodex-only files (e.g. the
                extra native agents).
  2. DE-CLAUDE SCAN — flags *model-facing* Claude-isms in the synced content
                (agent/skill prose, hook strings the model reads) while
                allowlisting legit protocol/identifier/path references. Does NOT
                auto-rewrite — surfaces what a human (or upstream) must address.
  3. VERIFY   — py_compile changed Python + run the vendored_hooks test suite.
  4. DEPLOY   — (opt-in) copy synced files into the runtime plugin cache.

What it deliberately does NOT touch:
  - prompt-empirica.md / empirica-system-prompt.md — curated, canonical,
    already de-Claude'd. Not a sync target.
  - The hook Python's internal `claude_session_id` vars, `~/.claude` CC-compat
    paths, hook-contract docstrings — load-bearing, vendored verbatim.

Default is DRY-RUN. Pass --apply to write, --deploy to push to the cache.

Usage:
    python3 scripts/setup-codex.py                 # dry-run: show drift + flags
    python3 scripts/setup-codex.py --apply         # write drifted files
    python3 scripts/setup-codex.py --apply --deploy
    python3 scripts/setup-codex.py --ref develop --empirica ~/empirical-ai/empirica
"""
from __future__ import annotations

import argparse
import ast
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "codex-rs" / "codex-empirica-plugin"
ASSETS = PLUGIN / "assets"
DEFAULT_EMPIRICA = Path.home() / "empirical-ai" / "empirica"
EMP_PLUGIN = "empirica/plugins/claude-code-integration"

# ecodex vendored dir → empirica source subdir
DIR_MAP = {
    ASSETS / "hooks_scripts" / "hooks": f"{EMP_PLUGIN}/hooks",
    ASSETS / "hooks_scripts" / "lib": f"{EMP_PLUGIN}/lib",
    ASSETS / "hooks_scripts" / "scripts": f"{EMP_PLUGIN}/scripts",
    ASSETS / "agents": f"{EMP_PLUGIN}/agents",
}

# Hooks ecodex has deliberately RETIRED (pre-adoption dead-surface prune,
# 2026-06-24): the loop/listener install+uninstall-pickup family drove Claude
# Code's CronCreate/`/loop` + curl-listener arming, which ecodex replaces with
# the native ntfy listener (core/src/ntfy_listener.rs) + session-monitor-arm +
# the `empirica loop`/`listener` CLI. Excluded from BOTH re-vendor and the
# "NEW upstream" report so they don't creep back on the next sync.
RETIRED = {
    "loop-install-pickup.py",
    "loop-uninstall-pickup.py",
    "listener-install-pickup.py",
    "listener-uninstall-pickup.py",
}

# ── Skills policy ───────────────────────────────────────────────────
# Every skill in core's open plugin is classified here. A skill core adds fails
# `--check-skills` until someone decides, which is the whole point: "bundled, or
# listed with a reason" is checked, not remembered.
#   sync  vendored from core with `transform_skill`; never hand-edit the copy.
#   fork  hand-maintained here (de-Claude'd and edited); drift is reported,
#         never overwritten.
#   skip  not bundled; the reason is required.
SKILLS: dict[str, tuple[str, str]] = {
    # sync: single-file skills; the only Claude-only token is AskUserQuestion, rewritten
    "architecture-review": ("sync", ""),
    "capability-review": ("sync", ""),
    "epistemic-gardening": ("sync", ""),
    "graph-harvest": ("sync", ""),
    "pre-action-grounding": ("sync", ""),
    "reporting-discipline": ("sync", ""),
    "source-show": ("sync", ""),
    # fork: bundled, hand-maintained
    "artifact-graph": ("fork", "hand de-Claude'd; core has moved"),
    "authoring-guidance": ("fork", "hand de-Claude'd"),
    "code-audit": ("fork", "hand de-Claude'd; core has moved"),
    "code-docs-align": ("fork", "hand de-Claude'd; core has moved"),
    "dispatch-agent": ("fork", "hand de-Claude'd"),
    "eat-the-broccoli": ("fork", "vendored through core's copy with a hand-written notice"),
    "empirica-constitution": ("fork", "ecodex's own routing index"),
    "epistemic-persistence-protocol": ("fork", "hand de-Claude'd"),
    "epistemic-transaction": ("fork", "hand de-Claude'd; core has moved"),
    "ewm-interview": ("fork", "hand de-Claude'd; core has moved"),
    "forecast": ("fork", "hand de-Claude'd; core has moved"),
    "practice-model": ("fork", "hand edited: agent paragraph, headings"),
    "pre-publish": ("fork", "ecodex's own release references"),
    "render": ("fork", "hand edited: apply_patch, mdview fallback"),
    # skip: not bundled
    "agent-pipeline": ("skip", "ships scripts and prompts for tiered Agent-tool runs; not run under codex's spawn_agent"),
    "agent-review": ("skip", "reads Claude Code transcripts and ships scripts; needs a codex port"),
    "epistemic-editing": ("skip", "ships a galley.py renderer and config; not run under codex"),
    "inbox-listener": ("skip", "arms a Monitor listener; ecodex's native ntfy listener replaces it"),
    "loop-cron": ("skip", "drives /loop and CronCreate, which codex does not have"),
    "services-auditor": ("skip", "schedules itself with /loop; the scan is `empirica scan --explain`"),
}
# Bundled skills that core does not have.
ECODEX_ONLY_SKILLS = {"diagnose", "onboard"}

# Claude-only constructs rewritten for synced skills. Anything else Claude-specific
# is left for the de-Claude scan to flag.
SKILL_TOOL_RENAMES = (
    ("AskUserQuestion", "request_user_input"),
    # source-show's harness table names Claude Code only; ecodex is a harness too.
    ("The `empirica` CLI (Claude Code with the core plugin)", "The `empirica` CLI (ecodex, or Claude Code with the core plugin)"),
    # core's epistemic-gardening sends the mesh FYI through a skill ecodex does not bundle.
    ("`/cortex-mailbox-send`, Flavor 1, canonical 3-form target", "`cortex_collab`, canonical 3-form target"),
)


def transform_skill(text: str) -> str:
    """The Codex rewrite applied to a synced skill's text."""
    for old, new in SKILL_TOOL_RENAMES:
        text = text.replace(old, new)
    return text


def skills_policy_problems(core_skills: set[str], bundled: set[str]) -> list[str]:
    """What is wrong between core's skills, the policy table and what is bundled."""
    problems = []
    for name in sorted(core_skills - SKILLS.keys()):
        problems.append(f"core skill {name!r} is not classified in SKILLS (sync, fork or skip with a reason)")
    for name in sorted(SKILLS.keys() - core_skills):
        problems.append(f"SKILLS lists {name!r}, which core no longer has: remove or reclassify it")
    for name, (kind, reason) in sorted(SKILLS.items()):
        if kind not in {"sync", "fork", "skip"}:
            problems.append(f"{name!r}: unknown kind {kind!r}")
        elif kind in {"fork", "skip"} and not reason.strip():
            problems.append(f"{name!r} is {kind} with no reason")
        elif kind in {"sync", "fork"} and name not in bundled:
            problems.append(f"{name!r} is {kind} but is not in the plugin's skills directory")
        elif kind == "skip" and name in bundled:
            problems.append(f"{name!r} is skip but is bundled: reclassify it")
    for name in sorted(bundled - SKILLS.keys() - ECODEX_ONLY_SKILLS):
        problems.append(f"bundled skill {name!r} is in neither SKILLS nor ECODEX_ONLY_SKILLS")
    return problems


# ── De-Claude scan ──────────────────────────────────────────────────
# A flagged string contains any of these → legit (identifier / path / hook
# contract / the genericized terminal fallback), never model-facing identity.
_ALLOW_SUBSTR = (
    # synced skills that name Claude Code accurately, as a fact about another harness or a report
    # (the scan compares against lowercased lines)
    "it counts what the ai ran through claude code on this machine",
    "only the cortex connector (claude.ai, cowork, a phone)",
    "(ecodex, or claude code with the core plugin)",
    "claude_session_id", "claude_task_id", "parent_claude_session_id",
    "subagent_claude_session_id", "stdin_claude_session_id", "_claude_sid",
    "existing_claude_id", "mcp__claude-in-chrome", "claude-in-chrome",
    "~/.claude", "/.claude/", ".claude/plugins", ".claude/projects",
    "claude_md", "claude.md", "settings.json", "ai_id='claude-code'",
    'ai_id="claude-code"', "'claude-code', none", "[claude-code, none]",
)


def _emitted_strings(tree: ast.AST):
    """Yield (lineno, value) for str literals that are NOT docstrings.

    Comments/docstrings are invisible to the model; emitted string literals
    (additionalContext, nudge text, f-string templates) are what it reads.
    """
    skip = set()  # docstrings + f-string parts (counted via their JoinedStr)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(getattr(body[0], "value", None), ast.Constant)
                    and isinstance(body[0].value.value, str)):
                skip.add(id(body[0].value))
        elif isinstance(node, ast.JoinedStr):
            for v in node.values:
                if isinstance(v, ast.Constant):
                    skip.add(id(v))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
            yield node.lineno, node.value
        elif isinstance(node, ast.JoinedStr):  # f-string: join its literal parts
            parts = [v.value for v in node.values
                     if isinstance(v, ast.Constant) and isinstance(v.value, str)]
            if parts:
                yield node.lineno, " ".join(parts)


def declaude_flags(path: Path, text: str) -> list[tuple[int, str]]:
    """Return [(lineno, snippet)] of MODEL-FACING Claude-isms worth surfacing.

    .md  → prose the model reads; any standalone 'claude' (minus allowlist).
    .py  → AST-scan string literals only (NOT comments/docstrings, which the
           model never sees); flag any 'claude' in an emitted string.
    """
    flags: list[tuple[int, str]] = []
    if path.suffix == ".md":
        for i, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            if "claude" in low and not any(a in low for a in _ALLOW_SUBSTR):
                flags.append((i, line.strip()[:100]))
        return flags
    # .py — only emitted string literals (comments/docstrings excluded by AST)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return flags
    seen = set()
    for lineno, val in _emitted_strings(tree):
        low = val.lower()
        if "claude" not in low:
            continue
        snippet = " ".join(val.split())[:100]
        key = (lineno, snippet)
        if key in seen:
            continue
        # 'setup-claude-code' in an emitted hint IS a real ecodex de-Claude
        # target (should say setup-codex) — flag it explicitly.
        if "setup-claude-code" in low:
            seen.add(key)
            flags.append(key)
            continue
        # otherwise allow the genericized fallback literal + CC-compat paths +
        # identifiers; flag only genuine model-facing prose.
        if "claude-code" in low or ".claude" in low or any(a in low for a in _ALLOW_SUBSTR):
            continue
        seen.add(key)
        flags.append(key)
    return flags


# ── git source access ───────────────────────────────────────────────
def git_show(emp: Path, ref: str, relpath: str) -> bytes:
    r = subprocess.run(
        ["git", "-C", str(emp), "show", f"{ref}:{relpath}"],
        capture_output=True,
    )
    if r.returncode != 0:
        detail = r.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(f"git show failed for {ref}:{relpath}: {detail}")
    return r.stdout


def git_ls(emp: Path, ref: str, reldir: str) -> list[str]:
    r = subprocess.run(
        ["git", "-C", str(emp), "ls-tree", "--name-only", ref, f"{reldir}/"],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        detail = r.stderr.strip()
        raise RuntimeError(f"git ls-tree failed for {ref}:{reldir}: {detail}")
    return [Path(p).name for p in r.stdout.split("\n") if p.strip() and not p.endswith("/")]


def git_ls_files(emp: Path, ref: str, reldir: str) -> list[str]:
    """Every file under reldir at ref, as paths relative to reldir."""
    r = subprocess.run(
        ["git", "-C", str(emp), "ls-tree", "-r", "--name-only", ref, f"{reldir}/"],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"git ls-tree failed for {ref}:{reldir}: {r.stderr.strip()}")
    return [p[len(reldir) + 1:] for p in r.stdout.split("\n") if p.strip()]


def core_skill_names(emp: Path, ref: str) -> set[str]:
    r = subprocess.run(
        ["git", "-C", str(emp), "ls-tree", "--name-only", "-d", ref, f"{EMP_PLUGIN}/skills/"],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"git ls-tree failed for {ref}:{EMP_PLUGIN}/skills: {r.stderr.strip()}")
    return {Path(p).name for p in r.stdout.split("\n") if p.strip()}


def sync_skills(emp: Path, ref: str, apply: bool, sync: "Sync") -> None:
    """Vendor the `sync` skills, transformed. Fork and skip skills are never touched."""
    skills_dir = PLUGIN / "skills"
    for name, (kind, _reason) in sorted(SKILLS.items()):
        if kind != "sync":
            continue
        reldir = f"{EMP_PLUGIN}/skills/{name}"
        for rel in git_ls_files(emp, ref, reldir):
            if rel == "README.md":
                continue  # human docs for core's plugin; ecodex's skills carry only what the model reads
            blob = git_show(emp, ref, f"{reldir}/{rel}")
            try:
                text = transform_skill(blob.decode("utf-8"))
                out = text.encode("utf-8")
            except UnicodeDecodeError:
                out = blob  # a binary file travels as it is
            target = skills_dir / name / rel
            if not target.exists() or target.read_bytes() != out:
                sync.drifted.append(target)
                if apply:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(out)


def report_fork_drift(emp: Path, ref: str) -> None:
    """How far each hand-maintained skill is from core's current copy (information only)."""
    rows = []
    for name, (kind, _reason) in sorted(SKILLS.items()):
        if kind != "fork":
            continue
        try:
            core = git_show(emp, ref, f"{EMP_PLUGIN}/skills/{name}/SKILL.md").decode("utf-8", "replace").splitlines()
        except RuntimeError:
            continue
        ours = (PLUGIN / "skills" / name / "SKILL.md").read_text("utf-8", errors="replace").splitlines()
        import difflib
        n = sum(1 for d in difflib.unified_diff(core, ours, lineterm="", n=0) if d[:1] in "+-" and d[:3] not in ("+++", "---"))
        rows.append((n, name))
    print("\nFORK DRIFT (hand-maintained skills vs core's copy; changed lines, information only):")
    for n, name in sorted(rows, reverse=True):
        print(f"  {n:5d}  {name}")


# ── pipeline phases ─────────────────────────────────────────────────
@dataclass
class Sync:
    """What one import pass found, and (with --apply) wrote."""

    drifted: list[Path] = field(default_factory=list)
    deployable: list[Path] = field(default_factory=list)
    new_upstream: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)  # new lib files a vendored hook imports
    sources: dict[str, str] = field(default_factory=dict)  # vendored .py path → post-sync text
    flags: dict[str, list[tuple[int, str]]] = field(default_factory=dict)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="empirica → ecodex import + de-Claude pipeline")
    ap.add_argument("--apply", action="store_true", help="write drifted files (default: dry-run)")
    ap.add_argument("--deploy", action="store_true", help="copy synced files to runtime cache")
    ap.add_argument("--ref", default="develop", help="empirica git ref to import from")
    ap.add_argument("--empirica", default=str(DEFAULT_EMPIRICA), help="empirica repo path")
    ap.add_argument("--no-verify", action="store_true", help="skip py_compile + tests")
    ap.add_argument("--check-skills", action="store_true",
                    help="offline gate: every core skill is classified in SKILLS and what is bundled matches; exit 1 on a problem")
    return ap.parse_args()


def sync_dir(
    emp: Path,
    ref: str,
    eco_dir: Path,
    emp_reldir: str,
    emp_files: set[str],
    apply: bool,
    sync: Sync,
) -> None:
    """IMPORT one vendored directory: sync drifted files, scan them, note new upstream files.

    Raises RuntimeError when a file cannot be read from empirica.
    """
    eco_files = {p.name for p in eco_dir.iterdir() if p.is_file()}

    # files ecodex vendors → sync if drifted
    for name in sorted(eco_files):
        if name in RETIRED:
            continue  # deliberately retired — never re-vendor
        if name not in emp_files:
            if name.endswith(".py"):  # ecodex-only, untouched, but its imports still count
                local = eco_dir / name
                sync.sources[str(local)] = local.read_text("utf-8", errors="replace")
            continue  # ecodex-only (e.g. native agents) — leave untouched
        blob = git_show(emp, ref, f"{emp_reldir}/{name}")
        target = eco_dir / name
        sync.deployable.append(target)
        if name.endswith(".py"):
            sync.sources[str(target)] = blob.decode("utf-8", "replace")
        if target.read_bytes() != blob:
            sync.drifted.append(target)
            if apply:
                target.write_bytes(blob)
        # scan the (post-sync) content for model-facing claude-isms
        try:
            f = declaude_flags(target, blob.decode("utf-8", "replace"))
            if f:
                sync.flags[str(target.relative_to(REPO))] = f
        except Exception:
            pass

    # empirica-NEW files ecodex doesn't vendor yet (retired ones suppressed)
    for name in sorted(emp_files - eco_files):
        if name.startswith(".") or name.endswith((".pyc",)) or name in RETIRED:
            continue
        sync.new_upstream.append(f"{emp_reldir}/{name}")


def _imported_modules(source: str) -> set[str]:
    """Top-level module names a Python source imports, at any depth (inside functions too)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def missing_lib_imports(
    sources: dict[str, str],
    upstream_lib: set[str],
    vendored_lib: set[str],
    read_upstream,
) -> list[str]:
    """Upstream hooks/lib files that vendored code imports and ecodex does not carry yet.

    Vendored hooks import lib modules by bare name (the lib directory is on sys.path), so
    a hook that gains an import of a new lib module fails at import on codex seats unless
    that file arrives with it. Follows imports between new lib files (breadth first, each
    file once, so cycles end) and never offers a RETIRED file.
    """
    wanted: list[str] = []
    seen: set[str] = set()
    queue = list(sources.values())
    while queue:
        for module in sorted(_imported_modules(queue.pop(0))):
            fname = f"{module}.py"
            if fname in seen or fname in vendored_lib or fname in RETIRED:
                continue
            if fname not in upstream_lib:
                continue
            seen.add(fname)
            wanted.append(fname)
            queue.append(read_upstream(fname))
    return wanted


def add_imported_lib_files(
    emp: Path, ref: str, apply: bool, sync: Sync, upstream_files: dict[Path, set[str]]
) -> None:
    """Copy the new lib files a vendored hook imports; leave every other new file as reported."""
    lib_dir = ASSETS / "hooks_scripts" / "lib"
    lib_reldir = DIR_MAP[lib_dir]
    vendored = {p.name for p in lib_dir.iterdir() if p.is_file()}
    wanted = missing_lib_imports(
        sync.sources,
        upstream_files[lib_dir],
        vendored,
        lambda n: git_show(emp, ref, f"{lib_reldir}/{n}").decode("utf-8", "replace"),
    )
    for name in wanted:
        blob = git_show(emp, ref, f"{lib_reldir}/{name}")
        target = lib_dir / name
        if apply:
            target.write_bytes(blob)
        sync.drifted.append(target)
        sync.deployable.append(target)
        sync.sources[str(target)] = blob.decode("utf-8", "replace")
        sync.added.append(f"{lib_reldir}/{name}")
        if f"{lib_reldir}/{name}" in sync.new_upstream:
            sync.new_upstream.remove(f"{lib_reldir}/{name}")


def import_vendored(emp: Path, ref: str, apply: bool) -> Sync | None:
    """IMPORT every DIR_MAP directory. None (after saying why) when empirica can't be read."""
    try:
        upstream_files = {
            eco_dir: set(git_ls(emp, ref, emp_reldir))
            for eco_dir, emp_reldir in DIR_MAP.items()
        }
    except RuntimeError as exc:
        print(f"✗ cannot inspect empirica source: {exc}", file=sys.stderr)
        return None

    sync = Sync()
    for eco_dir, emp_reldir in DIR_MAP.items():
        try:
            sync_dir(emp, ref, eco_dir, emp_reldir, upstream_files[eco_dir], apply, sync)
        except RuntimeError as exc:
            print(f"✗ cannot read empirica source: {exc}", file=sys.stderr)
            return None
    try:
        add_imported_lib_files(emp, ref, apply, sync, upstream_files)
    except RuntimeError as exc:
        print(f"✗ cannot read empirica source: {exc}", file=sys.stderr)
        return None
    return sync


def scan_skills(flags: dict[str, list[tuple[int, str]]]) -> None:
    """DE-CLAUDE scan of the vendored skills (scan-only, not in DIR_MAP on purpose).

    Skills are a *snapshot* layer — ecodex vendors them once and de-Claudes
    in place; they are NOT re-synced from empirica (no DIR_MAP entry), so a
    human's de-Claude edits here are durable. But they ARE the largest
    model-facing surface (pinned skill bodies + descriptions inject into the
    model's context every session), and a DIR_MAP-only scan silently skipped
    them — giving false "clean" reports. Scan the local copies so any
    Claude-ism (regression or newly-vendored skill) surfaces here too.
    """
    skills_dir = PLUGIN / "skills"
    if not skills_dir.exists():
        return
    for md in sorted(skills_dir.rglob("*.md")):
        try:
            f = declaude_flags(md, md.read_text("utf-8", errors="replace"))
            if f:
                flags[str(md.relative_to(REPO))] = f
        except Exception:
            pass


def report(sync: Sync, apply: bool) -> None:
    print(f"DRIFTED ({len(sync.drifted)}):")
    for p in sync.drifted:
        print(f"  {'updated' if apply else 'would update'}  {p.relative_to(REPO)}")
    if not sync.drifted:
        print("  (in sync)")

    if sync.added:
        print(f"\nADDED because a vendored hook imports them ({len(sync.added)}):")
        for n in sync.added:
            print(f"  + {n}")

    if sync.new_upstream:
        print(f"\nNEW upstream files ecodex doesn't vendor ({len(sync.new_upstream)}):")
        for n in sync.new_upstream:
            print(f"  + {n}")

    if not sync.flags:
        print("\nDE-CLAUDE FLAGS: none (no model-facing Claude-isms in synced content)")
        return
    total = sum(len(v) for v in sync.flags.values())
    print(f"\nDE-CLAUDE FLAGS — model-facing Claude-isms ({total} in {len(sync.flags)} files):")
    for fpath, fl in sync.flags.items():
        print(f"  {fpath}")
        for ln, txt in fl[:6]:
            print(f"    :{ln}  {txt}")
        if len(fl) > 6:
            print(f"    … +{len(fl) - 6} more")
    print("  ↳ verbatim hook internals are excluded; these are prose the model reads.")


def verify(drifted: list[Path]) -> bool:
    """VERIFY: py_compile the changed Python, then run the vendored-hook tests."""
    changed_py = [p for p in drifted if p.suffix == ".py"]
    if changed_py:
        print("\nVERIFY py_compile:")
        r = subprocess.run([sys.executable, "-m", "py_compile", *map(str, changed_py)])
        print("  OK" if r.returncode == 0 else "  ✗ FAILED")
        if r.returncode != 0:
            return False
    print("VERIFY vendored_hooks tests:")
    r = subprocess.run(
        [sys.executable, "-m", "pytest",
         "codex-rs/codex-empirica-plugin/tests/vendored_hooks/", "-q"],
        cwd=REPO,
    )
    if r.returncode != 0:
        print("  ✗ tests failed")
        return False
    return True


def deploy(deployable: list[Path]) -> None:
    """DEPLOY the synced hook files into the newest runtime plugin cache."""
    cache = Path.home() / ".codex" / "plugins" / "cache" / "empiricaAI" / "empirica"
    vers = sorted([d for d in cache.glob("*/") if d.is_dir()]) if cache.exists() else []
    if not vers:
        print("\nDEPLOY: no runtime cache found, skipped")
        return
    cdir = vers[-1] / "hooks_scripts"
    print(f"\nDEPLOY → {cdir}:")
    deployed = 0
    for p in deployable:
        # map assets/hooks_scripts/<sub>/<f> → cache/hooks_scripts/<sub>/<f>
        try:
            sub = p.relative_to(ASSETS / "hooks_scripts")
        except ValueError:
            continue  # agents/ not under hooks_scripts → skip cache deploy
        dest = cdir / sub
        cache_differs = not dest.exists() or dest.read_bytes() != p.read_bytes()
        if dest.parent.exists() and cache_differs:
            dest.write_bytes(p.read_bytes())
            print(f"  deployed {sub}")
            deployed += 1
    if not deployed:
        print("  (already in sync)")


# ── main pipeline ───────────────────────────────────────────────────
def main() -> int:
    args = parse_args()

    emp = Path(args.empirica).expanduser()
    if not (emp / ".git").exists():
        print(f"✗ empirica repo not found at {emp}", file=sys.stderr)
        return 2

    if args.check_skills:
        bundled = {p.name for p in (PLUGIN / "skills").iterdir() if p.is_dir() and not p.name.startswith(".")}
        problems = skills_policy_problems(core_skill_names(emp, args.ref), bundled)
        for line in problems:
            print(f"✗ {line}", file=sys.stderr)
        if not problems:
            kinds = [k for k, _ in SKILLS.values()]
            print(f"✓ skills policy: {len(SKILLS)} core skills classified "
                  f"(sync {kinds.count('sync')}, fork {kinds.count('fork')}, skip {kinds.count('skip')}), "
                  f"{len(ECODEX_ONLY_SKILLS)} ecodex-only")
        return 1 if problems else 0

    missing_targets = [path for path in DIR_MAP if not path.is_dir()]
    if missing_targets:
        for path in missing_targets:
            print(f"✗ vendored target directory missing: {path}", file=sys.stderr)
        return 2

    mode = "APPLY" if args.apply else "dry-run"
    print(f"setup-codex: importing from {emp.name}@{args.ref}  ({mode})\n")

    sync = import_vendored(emp, args.ref, args.apply)
    if sync is None:
        return 2
    sync_skills(emp, args.ref, args.apply, sync)
    scan_skills(sync.flags)
    report(sync, args.apply)
    report_fork_drift(emp, args.ref)

    if args.apply and not args.no_verify and not verify(sync.drifted):
        return 1
    if args.apply and args.deploy:
        deploy(sync.deployable)
    if args.apply:
        stamp_vendor_vintage(emp, args.ref)

    print(f"\nDone. {'Wrote' if args.apply else 'Dry-run —'} {len(sync.drifted)} file(s)"
          f"{'.' if args.apply else '; re-run with --apply to write.'}")
    return 0


def stamp_vendor_vintage(emp: Path, ref: str) -> None:
    """Record the vendored empirica vintage in the plugin manifest.

    `empiricaVendorVersion` (+ source commit) is an extra manifest field —
    codex's RawPluginManifest ignores unknown keys, so this is diagnostics
    metadata only. The `version` field (which drives the plugin cache path)
    is deliberately NOT rolled here; that is a separate decision.
    """
    import json as _json

    manifest_path = REPO / "codex-rs" / "codex-empirica-plugin" / "manifest.json"
    try:
        pyproject = subprocess.run(
            ["git", "show", f"{ref}:pyproject.toml"],
            cwd=emp, capture_output=True, text=True, check=True,
        ).stdout
        version = next(
            line.split('"')[1] for line in pyproject.splitlines()
            if line.strip().startswith("version =")
        )
        commit = subprocess.run(
            ["git", "rev-parse", f"{ref}^{{commit}}"], cwd=emp,
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, StopIteration, IndexError) as exc:
        print(f"  ⚠ vintage stamp skipped: {exc}", file=sys.stderr)
        return
    manifest = _json.loads(manifest_path.read_text(encoding="utf-8"))
    stamp = {"empiricaVendorVersion": version, "empiricaVendorCommit": commit[:12]}
    if all(manifest.get(k) == v for k, v in stamp.items()):
        return
    manifest.update(stamp)
    manifest_path.write_text(_json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"  stamped manifest vintage: empirica {version} @ {commit[:12]}")


if __name__ == "__main__":
    raise SystemExit(main())
