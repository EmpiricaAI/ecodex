"""Unit tests for scripts/name_census.py: the checker, with a small fake registry.

The registry loaders (empirica's parser, the source trees, the schema) are exercised by the
census's own `--control` run in CI; these tests pin the checking logic, one kind of name at a
time, each with a near miss the checker must NOT flag.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import name_census as nc  # noqa: E402


def _parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="empirica")
    root.add_argument("--version", action="store_true")
    sub = root.add_subparsers(dest="cmd")
    goals = sub.add_parser("goals-list")
    goals.add_argument("--ai-id")
    goals.add_argument("--uncapped", action="store_true")
    goals.add_argument("--output", choices=["human", "json"])
    sentinel = sub.add_parser("sentinel")
    ssub = sentinel.add_subparsers(dest="action")
    mode = ssub.add_parser("mode")
    mode.add_argument("--output")
    ssub.add_parser("status")
    sub.add_parser("note").add_argument("text", nargs="?")
    return root


def _registry() -> nc.Registry:
    return nc.Registry(
        parser=_parser(),
        env_tokens={"EMPIRICA_SESSION_DB", "ECODEX_CORTEX_PULL"},
        feature_keys={"shell_tool", "plugins"},
        tui_keys={"status_line", "theme"},
        skill_names={"practice-model", "forecast"},
        slash_commands={"model", "new"},
        tool_names={"cortex_collab", "cortex_propose"},
    )


def _run(text: str, allow: set[str] | None = None) -> list[tuple[str, str]]:
    findings = nc.check_text(text, "doc.md", _registry(), allow or set())
    return [(f.kind, f.name) for f in findings]


def test_a_real_command_with_real_flags_is_clean():
    assert _run("Run `empirica goals-list --uncapped --output json` first.") == []


def test_a_phantom_verb_is_flagged():
    assert _run("Run `empirica goals-get --id 3`.") == [("verb", "goals-get")]


def test_a_phantom_flag_on_a_real_verb_is_flagged():
    assert _run("`empirica goals-list --limitt 5`") == [("flag", "goals-list --limitt")]


def test_a_flag_in_equals_form_and_with_trailing_punctuation_is_resolved():
    assert _run("Use `empirica goals-list --output=json`, then stop.") == []


def test_a_nested_verb_is_resolved_and_a_phantom_sub_verb_is_flagged():
    assert _run("`empirica sentinel mode --output json`") == []
    assert _run("`empirica sentinel modee`") == [("verb", "sentinel modee")]


def test_a_flag_after_a_pipe_belongs_to_the_other_command():
    assert _run("`empirica goals-list --output json | jq --raw-output .`") == []


def test_positional_arguments_are_not_taken_for_verbs():
    assert _run("`empirica note remember the milk`") == []


def test_prose_outside_code_is_not_read_as_a_command():
    assert _run("The empirica plugin and the empirica cli run hooks.") == []


def test_placeholders_and_global_flags_are_ignored():
    assert _run("`empirica <verb> --help` and `empirica --version`") == []


def test_fenced_blocks_are_read_and_the_line_number_is_the_commands():
    text = "intro\n\n```bash\nempirica goals-list\nempirica phantom-verb\n```\n"
    findings = nc.check_text(text, "doc.md", _registry(), set())
    assert [(f.name, f.line) for f in findings] == [("phantom-verb", 5)]


def test_a_known_env_var_is_clean_and_an_unknown_one_is_flagged_even_in_prose():
    assert _run("Set EMPIRICA_SESSION_DB and ECODEX_CORTEX_PULL.") == []
    assert _run("Set ECODEX_NOT_A_THING first.") == [("env", "ECODEX_NOT_A_THING")]


def test_a_bare_prefix_with_a_glob_is_not_an_env_var():
    assert _run("every EMPIRICA_* variable") == []


def test_features_and_tui_keys_are_checked_against_their_registries():
    assert _run("Enable features.shell_tool and set tui.status_line.") == []
    assert _run("Enable features.shell_tol.") == [("feature", "features.shell_tol")]
    assert _run("Set tui.status_lines.") == [("tui-key", "tui.status_lines")]


def test_skill_references_resolve_against_skills_and_slash_commands():
    assert _run("Load `/practice-model` or type `/model`.") == []
    assert _run("Load `/practice-modle`.") == [("skill", "/practice-modle")]


def test_a_path_is_not_a_skill_reference():
    assert _run("Edit `/etc/hosts` and `/tmp/x`.") == []


def test_the_allowlist_silences_exactly_the_listed_name():
    text = "Load `/gone-skill` and `/other-gone`."
    assert _run(text, {"skill:/gone-skill"}) == [("skill", "/other-gone")]


def test_allowlist_parsing_keeps_kind_and_name_and_requires_a_reason():
    allow = nc.parse_allowlist("skill:/gone-skill  # removed from core 1.18, kept for old installs\n")
    assert allow == {"skill:/gone-skill"}
    with pytest.raises(ValueError):
        nc.parse_allowlist("skill:/gone-skill\n")


def test_the_control_text_is_flagged_once_per_kind_by_a_working_registry():
    findings = nc.check_text(nc.CONTROL_TEXT, "control", _registry(), set())
    assert {f.kind for f in findings} == {"verb", "flag", "env", "feature", "tui-key", "skill", "tool"}


def test_a_flag_named_inside_a_quoted_argument_is_text_not_a_flag():
    assert _run("`empirica goals-list --ai-id \"names the --bogus flag\" --uncapped`") == []
    assert _run("`empirica goals-list --ai-id 'x --bogus' --uncapped`") == []


def test_a_real_phantom_flag_outside_the_quotes_is_still_flagged():
    got = _run("`empirica goals-list --ai-id \"x --ok\" --bogus2`")
    assert got == [("flag", "goals-list --bogus2")]


def test_a_real_cortex_tool_is_clean_and_a_phantom_one_is_flagged():
    assert _run("Send it with `cortex_collab` or `cortex_propose`.") == []
    assert _run("Send it with `cortex_colab`.") == [("tool", "cortex_colab")]


def test_a_near_miss_that_is_not_a_cortex_tool_is_not_flagged():
    assert _run("The cortex plugin and a cortex layer; see cortex.md.") == []


def test_the_tool_names_snapshot_loads_and_names_the_tools_ecodex_ships():
    names = nc._tool_names()
    assert len(names) >= nc.MIN_SIZES["tools"]
    assert {"cortex_collab", "cortex_propose"} <= names
