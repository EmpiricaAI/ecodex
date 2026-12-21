#!/usr/bin/env python3
"""Name census: every name ecodex ships to the model must exist in a registry.

A model reads a prompt or a skill and runs what it names. A name nothing defines (a verb core
renamed, a flag that never existed, an environment variable nobody reads, a skill ecodex does not
bundle) fails at the model's expense, in the field, with no warning here. This checks the text
the model is given against what actually exists:

  verb     `empirica <verb> [<sub>]`        against empirica's own argparse tree
  flag     `--flag` on that command         against that command's parser (and its parents')
  env      EMPIRICA_* / ECODEX_*            against the tokens core's package and our source use
  feature  features.<key>                   against the FEATURES registry in codex-rs/features
  tui-key  tui.<key>                        against the generated config schema
  skill    `/<name>`                        against the bundled skills and codex's slash commands

Only text a person could not mistake for prose is read as a command: inline code spans and fenced
blocks. A deliberate exception goes in scripts/name_census_allow.txt with a reason.

`--control` is the positive control. It feeds a made-up bad name of each kind through the REAL
registries and fails unless each is flagged, and it fails if a registry came back implausibly small:
a census that finds nothing is only worth anything if it could have found something.

Exit 0 clean, 1 findings or a failed control, 2 a registry could not be loaded.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CODEX_RS = REPO / "codex-rs"
PLUGIN = CODEX_RS / "codex-empirica-plugin"
ALLOWLIST = Path(__file__).resolve().parent / "name_census_allow.txt"

# What the model is given. Hooks' printed strings are not covered here (their commands are
# checked by test_cli_parity.py); this is the markdown the model reads.
CORPUS_GLOBS = [
    "codex-rs/models-manager/prompt-empirica.md",
    "codex-rs/codex-empirica-plugin/assets/empirica-system-prompt.md",
    "codex-rs/codex-empirica-plugin/assets/agents/*.md",
    "codex-rs/codex-empirica-plugin/skills/**/*.md",
]

# A registry smaller than this was not loaded properly (measured 2026-12-16: 245 verbs).
MIN_SIZES = {"verbs": 150, "env": 100, "features": 20, "tui_keys": 10, "skills": 10, "slash": 20, "tools": 20}

SYSTEM_DIRS = {"tmp", "etc", "usr", "var", "home", "dev", "bin", "opt", "proc", "sys", "root",
               "mnt", "lib", "srv", "run", "boot", "media"}

CONTROL_TEXT = """\
Run `empirica census-phantom-verb` and `empirica goals-list --census-phantom-flag`.
Set ECODEX_CENSUS_PHANTOM_ENV. Enable features.census_phantom_feature and tui.census_phantom_key.
Load `/census-phantom-skill`. Call `cortex_census_phantom_tool`.
"""


@dataclass
class Registry:
    parser: argparse.ArgumentParser
    env_tokens: set[str]
    feature_keys: set[str]
    tui_keys: set[str]
    skill_names: set[str]
    slash_commands: set[str]
    tool_names: set[str] = field(default_factory=set)


@dataclass
class Finding:
    kind: str
    name: str
    file: str
    line: int

    def key(self) -> str:
        return f"{self.kind}:{self.name}"

    def __str__(self) -> str:
        return f"{self.file}:{self.line}: {self.kind} `{self.name}` is not in the registry"


# ---------------------------------------------------------------- the checker

_FENCE = re.compile(r"^(```|~~~)[^\n]*\n(.*?)^\1[ \t]*$", re.S | re.M)
_INLINE = re.compile(r"`([^`\n]+)`")
_COMMAND = re.compile(r"\bempirica\b((?:[ \t]+[^\s|;&<>`()]+)*)")
_ENV = re.compile(r"\b((?:EMPIRICA|ECODEX)_[A-Z0-9_]+)\b")
_FEATURE = re.compile(r"\bfeatures\.([a-z][a-z0-9_]*)\b")
_TUI = re.compile(r"\btui\.([a-z][a-z0-9_]*)\b")
_SKILL = re.compile(r"`/([a-z][a-z0-9-]{2,})`")
_TOOL = re.compile(r"\b(cortex_[a-z][a-z0-9_]*)\b")
_WORD = re.compile(r"^[a-z][a-z0-9-]*$")
_QUOTED = re.compile(r'"[^"\n]*"|\'[^\'\n]*\'')


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _code_spans(text: str):
    """(offset, string) of each fenced block and inline code span."""
    covered = []
    for m in _FENCE.finditer(text):
        covered.append((m.start(), m.end()))
        yield m.start(2), m.group(2)
    for m in _INLINE.finditer(text):
        if not any(a <= m.start() < b for a, b in covered):
            yield m.start(1), m.group(1)


def _subparsers(parser: argparse.ArgumentParser):
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices
    return None


def _options(parser: argparse.ArgumentParser) -> set[str]:
    return {opt for action in parser._actions for opt in action.option_strings}


def _check_command(tail: str, registry: Registry):
    """Yield (kind, name) for what is wrong in one `empirica <tail>` command."""
    tokens = tail.split()
    if not tokens or not _WORD.match(tokens[0]):
        return
    parser = registry.parser
    allowed = _options(parser)
    path: list[str] = []
    i = 0
    while i < len(tokens):
        choices = _subparsers(parser)
        word = tokens[i]
        if choices is None or not _WORD.match(word):
            break
        if word not in choices:
            yield ("verb", " ".join(path + [word]))
            return
        parser = choices[word]
        allowed |= _options(parser)
        path.append(word)
        i += 1
    for token in tokens[i:]:
        if not token.startswith("--"):
            continue
        flag = token.split("=", 1)[0].rstrip(",.;:)]}'\"")
        if not re.fullmatch(r"--[a-z][a-z0-9-]*", flag):
            continue
        if flag not in allowed:
            yield ("flag", f"{' '.join(path)} {flag}")


def check_text(text: str, filename: str, registry: Registry, allow: set[str]) -> list[Finding]:
    findings: list[Finding] = []

    def add(kind: str, name: str, offset: int) -> None:
        finding = Finding(kind, name, filename, _line_of(text, offset))
        if finding.key() not in allow:
            findings.append(finding)

    for start, span in _code_spans(text):
        # A quoted argument is text (an example finding may name a flag that does not exist).
        span = _QUOTED.sub('""', span)
        for m in _COMMAND.finditer(span):
            for kind, name in _check_command(m.group(1), registry):
                add(kind, name, start + m.start())
    for m in _ENV.finditer(text):
        if m.group(1) not in registry.env_tokens:
            add("env", m.group(1), m.start())
    for m in _FEATURE.finditer(text):
        if m.group(1) not in registry.feature_keys:
            add("feature", m.group(0), m.start())
    for m in _TUI.finditer(text):
        if m.group(1) not in registry.tui_keys:
            add("tui-key", m.group(0), m.start())
    for m in _TOOL.finditer(text):
        if m.group(1) not in registry.tool_names:
            add("tool", m.group(1), m.start())
    known = registry.skill_names | registry.slash_commands
    for m in _SKILL.finditer(text):
        name = m.group(1)
        if name not in known and name not in SYSTEM_DIRS:
            add("skill", f"/{name}", m.start())
    return findings


def parse_allowlist(text: str) -> set[str]:
    allow = set()
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        entry, _, reason = line.partition("#")
        if not reason.strip():
            raise ValueError(f"allowlist line {number}: `{entry.strip()}` has no reason after #")
        allow.add(entry.strip())
    return allow


# ---------------------------------------------------------------- the registries


class RegistryError(RuntimeError):
    pass


def _load_parser() -> argparse.ArgumentParser:
    try:
        from empirica.cli.cli_core import create_argument_parser
    except Exception as exc:  # noqa: BLE001
        raise RegistryError(
            "cannot import empirica's argparse tree (empirica.cli.cli_core): install empirica core; "
            f"a census with no instrument measured nothing ({exc})"
        ) from exc
    return create_argument_parser()


def _empirica_package_dir() -> Path:
    import empirica

    return Path(next(iter(empirica.__path__))).resolve()


def _tracked_files() -> list[Path]:
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "-z"], capture_output=True, check=True
    ).stdout
    return [REPO / p for p in out.decode().split("\0") if p]


def _env_tokens(corpus: set[Path]) -> set[str]:
    token = re.compile(rb"\b((?:EMPIRICA|ECODEX)_[A-Z0-9_]+)\b")
    found: set[str] = set()
    code_ext = {".rs", ".py", ".sh", ".toml", ".yml", ".yaml", ".json", ".js", ".ts"}
    for path in _tracked_files():
        if path.suffix in code_ext and path not in corpus and path != Path(__file__).resolve():
            if "test_name_census" in path.name:
                continue
            try:
                found.update(m.decode() for m in token.findall(path.read_bytes()))
            except OSError:
                continue
    for path in _empirica_package_dir().rglob("*.py"):
        try:
            found.update(m.decode() for m in token.findall(path.read_bytes()))
        except OSError:
            continue
    return found


def _feature_keys() -> set[str]:
    text = (CODEX_RS / "features" / "src" / "lib.rs").read_text(encoding="utf-8")
    return set(re.findall(r'key:\s*"([a-z0-9_]+)"', text)) | {"tool_registry"}


def _schema_keys(node, keys: set[str]) -> None:
    if isinstance(node, dict):
        props = node.get("properties")
        if isinstance(props, dict):
            keys.update(props)
        for value in node.values():
            _schema_keys(value, keys)
    elif isinstance(node, list):
        for item in node:
            _schema_keys(item, keys)


def _tui_keys() -> set[str]:
    schema = json.loads((CODEX_RS / "core" / "config.schema.json").read_text(encoding="utf-8"))
    tui = (schema.get("definitions") or schema.get("$defs") or {}).get("Tui")
    keys: set[str] = set()
    _schema_keys(tui, keys)
    return keys


def _skill_names() -> set[str]:
    return {p.name for p in (PLUGIN / "skills").iterdir() if p.is_dir()}


def _slash_commands() -> set[str]:
    text = (CODEX_RS / "tui" / "src" / "slash_command.rs").read_text(encoding="utf-8")
    body = text.split("pub enum SlashCommand {", 1)[1].split("\n}", 1)[0]
    names: set[str] = set()
    override: list[str] = []
    for raw in body.splitlines():
        line = raw.strip()
        attr = re.match(r'#\[strum\((?:serialize|to_string)\s*=\s*"([a-z0-9-]+)"', line)
        if attr:
            override.append(attr.group(1))
            continue
        variant = re.match(r"([A-Z][A-Za-z0-9]*)\s*[,(\{]?", line)
        if variant and not line.startswith(("//", "#")):
            kebab = re.sub(r"(?<!^)(?=[A-Z])", "-", variant.group(1)).lower()
            names.add(kebab)
            names.update(override)
            override = []
    return names


def _tool_names() -> set[str]:
    """The Cortex MCP tool names, from the snapshot scripts/gen_cortex_tool_names.py writes."""
    path = Path(__file__).resolve().parent / "cortex_tool_names.txt"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise RegistryError(f"cortex tool names not readable ({path.name}): {exc}") from exc
    return {ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")}


def corpus_files() -> list[Path]:
    files: list[Path] = []
    for pattern in CORPUS_GLOBS:
        files.extend(sorted(REPO.glob(pattern)))
    return files


def load_registry(corpus: list[Path]) -> Registry:
    return Registry(
        parser=_load_parser(),
        env_tokens=_env_tokens(set(corpus)),
        feature_keys=_feature_keys(),
        tui_keys=_tui_keys(),
        skill_names=_skill_names(),
        slash_commands=_slash_commands(),
        tool_names=_tool_names(),
    )


def _sizes(registry: Registry) -> dict[str, int]:
    verbs = _subparsers(registry.parser) or {}
    return {
        "verbs": len(verbs),
        "env": len(registry.env_tokens),
        "features": len(registry.feature_keys),
        "tui_keys": len(registry.tui_keys),
        "skills": len(registry.skill_names),
        "slash": len(registry.slash_commands),
        "tools": len(registry.tool_names),
    }


# ---------------------------------------------------------------- entry point


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    args.add_argument("--control", action="store_true", help="positive control only")
    options = args.parse_args(argv)

    corpus = corpus_files()
    try:
        registry = load_registry(corpus)
        allow = parse_allowlist(ALLOWLIST.read_text(encoding="utf-8")) if ALLOWLIST.exists() else set()
    except (RegistryError, ValueError, OSError, KeyError, IndexError) as exc:
        print(f"name census: registry not loaded: {exc}", file=sys.stderr)
        return 2

    sizes = _sizes(registry)
    small = {k: v for k, v in sizes.items() if v < MIN_SIZES[k]}
    if small:
        print(f"name census: implausibly small registries {small} (minimums {MIN_SIZES})", file=sys.stderr)
        return 2

    control = check_text(CONTROL_TEXT, "control", registry, set())
    missed = {"verb", "flag", "env", "feature", "tui-key", "skill", "tool"} - {f.kind for f in control}
    if missed:
        print(f"name census: the positive control was NOT flagged for {sorted(missed)}", file=sys.stderr)
        return 1
    if options.control:
        print(f"name census control: all 7 kinds flagged; registries {sizes}")
        return 0

    findings: list[Finding] = []
    for path in corpus:
        findings += check_text(path.read_text(encoding="utf-8"), str(path.relative_to(REPO)), registry, allow)
    for f in findings:
        print(f)
    print(
        f"name census: {len(corpus)} files, {len(findings)} findings; registries {sizes}; "
        f"control flagged all 7 kinds",
        file=sys.stderr,
    )
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
