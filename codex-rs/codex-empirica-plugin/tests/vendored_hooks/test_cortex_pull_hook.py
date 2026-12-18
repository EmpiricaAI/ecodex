"""cortex-pull.py pulls the org's skills and prompt layers from Cortex at session start.

ecodex-owned, not vendored. It calls core's `empirica skill-fetch --cortex`, which reads
Cortex with the seat's own sign-in and writes nothing. These tests run the script as codex
runs it, a subprocess fed the SessionStart payload on stdin, against a fake `empirica` on
PATH, so nothing touches the network. The fake serves a catalogue and content from a
fixture directory and logs every call.

Decisions under test (David, 2026-12-15): prompt layers are ADDED to the session context,
never replacing ecodex's own prompt; org skills install in their own directory and a
bundled skill of the same name wins; layers re-fetch only when the catalogue's sha256
changes; with Cortex unreachable the cache answers and the session is never blocked.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

_HOOK = (
    Path(__file__).resolve().parents[2]
    / "assets"
    / "hooks_scripts"
    / "hooks"
    / "cortex-pull.py"
)

_FAKE_EMPIRICA = textwrap.dedent(
    '''\
    #!{python}
    import json, os, sys
    from pathlib import Path
    fx = Path(os.environ["FAKE_CORTEX_DIR"])
    with open(fx / "calls.log", "a") as log:
        log.write(" ".join(sys.argv[1:]) + "\\n")
    if (fx / "down").exists():
        print(json.dumps({{"ok": False, "error": "Cortex unreachable"}}))
        sys.exit(1)
    args = sys.argv[1:]
    assert args[:2] == ["skill-fetch", "--cortex"], args
    if "--name" not in args:
        sys.stdout.write((fx / "catalogue.json").read_text())
        sys.exit(0)
    name = args[args.index("--name") + 1]
    body = fx / "content" / (name + ".json")
    if not body.exists():
        print(json.dumps({{"ok": False, "error": "not in the catalogue: " + name}}))
        sys.exit(1)
    sys.stdout.write(body.read_text())
    '''
)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class Cortex:
    """A fixture directory the fake `empirica` serves from."""

    def __init__(self, root: Path):
        self.dir = root / "cortex"
        (self.dir / "content").mkdir(parents=True)
        self.skills: list[str] = []
        self.layers: dict[str, tuple[int, str]] = {}
        self.bad_sha: set[str] = set()

    def skill(self, name: str, body: str = "body") -> None:
        text = f"---\nname: {name}\ndescription: org skill {name}\n---\n{body}\n"
        self.skills.append(name)
        (self.dir / "content" / f"{name}.json").write_text(
            json.dumps({"ok": True, "kind": "skill", "name": name, "sha256": _sha(text), "content": text})
        )

    def layer(self, name: str, text: str, version: int = 1) -> None:
        self.layers[name] = (version, text)
        served = "tampered" if name in self.bad_sha else text
        (self.dir / "content" / f"{name}.json").write_text(
            json.dumps(
                {"ok": True, "kind": "prompt", "name": name, "version": version,
                 "sha256": _sha(served), "catalogue_sha256": _sha(text), "content": served}
            )
        )

    def publish(self) -> None:
        catalogue = {
            "ok": True,
            "harness": "ecodex",
            "skills": [{"name": n, "fetch": f"/v1/skills/{n}?format=md"} for n in self.skills],
            "prompts": [
                {"name": n, "layer": n, "version": v, "sha256": _sha(t), "fetch": f"/v1/prompts/{n}"}
                for n, (v, t) in self.layers.items()
            ],
        }
        (self.dir / "catalogue.json").write_text(json.dumps(catalogue))

    def calls(self) -> list[str]:
        log = self.dir / "calls.log"
        return log.read_text().splitlines() if log.exists() else []

    def go_down(self) -> None:
        (self.dir / "down").write_text("")


@pytest.fixture
def world(tmp_path: Path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "empirica"
    fake.write_text(_FAKE_EMPIRICA.format(python=sys.executable))
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    bundled = tmp_path / "bundled"
    for name in ("source-show", "epistemic-gardening"):
        (bundled / name).mkdir(parents=True)
        (bundled / name / "SKILL.md").write_text(f"---\nname: {name}\n---\nbundled\n")
    codex_home = tmp_path / "codex"
    codex_home.mkdir()
    return {
        "cortex": Cortex(tmp_path),
        "bin": bin_dir,
        "bundled": bundled,
        "codex_home": codex_home,
        "home": tmp_path / "home",
        "tmp": tmp_path,
    }


def _run(world, stdin: str | None = None, **env):
    full_env = {
        **os.environ,
        "EMPIRICA_HARNESS": "codex",
        "HOME": str(world["home"]),
        "CODEX_HOME": str(world["codex_home"]),
        "PATH": f"{world['bin']}{os.pathsep}{os.environ['PATH']}",
        "FAKE_CORTEX_DIR": str(world["cortex"].dir),
        "ECODEX_BUNDLED_SKILLS_DIR": str(world["bundled"]),
        **env,
    }
    return subprocess.run(
        [sys.executable, str(_HOOK)],
        input=stdin if stdin is not None else json.dumps({"hook_event_name": "SessionStart"}),
        capture_output=True,
        text=True,
        env=full_env,
        cwd=world["tmp"],
        timeout=60,
    )


def _out(proc) -> dict:
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _org_skills(world) -> Path:
    return world["codex_home"] / "skills" / "cortex-org"


def test_prompt_layers_are_added_to_the_session_context_with_their_name_and_version(world):
    c = world["cortex"]
    c.layer("org", "ORG LAYER TEXT", version=3)
    c.layer("cortex", "CORTEX LAYER TEXT")
    c.publish()
    out = _out(_run(world))
    assert out["continue"] is True
    ctx = out["context"]
    assert "ORG LAYER TEXT" in ctx and "CORTEX LAYER TEXT" in ctx
    assert "org" in ctx and "v3" in ctx
    assert ctx.index("ORG LAYER TEXT") < ctx.index("CORTEX LAYER TEXT"), "layers keep the catalogue's order"


def test_org_skills_install_in_their_own_directory_and_a_bundled_name_wins(world):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.skill("source-show", body="ORG VERSION")
    c.publish()
    _out(_run(world))
    assert (_org_skills(world) / "cortex-handbook" / "SKILL.md").read_text().startswith("---\nname: cortex-handbook")
    assert not (_org_skills(world) / "source-show").exists(), "a bundled skill's name must not be shadowed"
    assert not (world["codex_home"] / "skills" / "cortex-handbook").exists(), "org skills stay in their own directory"


def test_a_layer_whose_content_does_not_match_the_catalogue_checksum_is_rejected(world):
    c = world["cortex"]
    c.bad_sha.add("org")
    c.layer("org", "REAL LAYER")
    c.layer("cortex", "GOOD LAYER")
    c.publish()
    ctx = _out(_run(world)).get("context", "")
    assert "GOOD LAYER" in ctx
    assert "tampered" not in ctx and "REAL LAYER" not in ctx


def test_unchanged_layers_are_not_fetched_again_and_still_reach_the_context(world):
    c = world["cortex"]
    c.layer("org", "ORG LAYER TEXT")
    c.publish()
    _out(_run(world))
    first = len([x for x in c.calls() if "--name org" in x])
    out = _out(_run(world))
    assert len([x for x in c.calls() if "--name org" in x]) == first, "same sha256: no second fetch"
    assert "ORG LAYER TEXT" in out["context"]


def test_a_changed_layer_is_fetched_again(world):
    c = world["cortex"]
    c.layer("org", "OLD TEXT")
    c.publish()
    _out(_run(world))
    c.layer("org", "NEW TEXT", version=2)
    c.publish()
    assert "NEW TEXT" in _out(_run(world))["context"]


def test_skills_are_not_refetched_inside_the_ttl_but_are_after_it(world):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.publish()
    _out(_run(world))
    fetches = lambda: len([x for x in c.calls() if "--name cortex-handbook" in x])  # noqa: E731
    assert fetches() == 1
    _out(_run(world))
    assert fetches() == 1, "inside the TTL the cached skill is kept"
    _out(_run(world, ECODEX_CORTEX_SKILL_TTL_SECONDS="0"))
    assert fetches() == 2, "a zero TTL refetches"


def test_with_cortex_unreachable_the_cache_answers_and_the_session_is_not_blocked(world):
    c = world["cortex"]
    c.layer("org", "CACHED ORG TEXT")
    c.skill("cortex-handbook")
    c.publish()
    _out(_run(world))
    c.go_down()
    proc = _run(world)
    out = _out(proc)
    assert out["continue"] is True
    assert "CACHED ORG TEXT" in out["context"]
    assert (_org_skills(world) / "cortex-handbook" / "SKILL.md").exists(), "skills stay installed offline"


def test_with_no_cache_and_cortex_down_it_prints_continue_and_nothing_else(world):
    world["cortex"].go_down()
    out = _out(_run(world))
    assert out == {"continue": True}


def test_a_skill_that_left_the_catalogue_is_removed_but_foreign_directories_are_not(world):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.skill("cortex-gardening")
    c.publish()
    _out(_run(world))
    foreign = world["codex_home"] / "skills" / "my-own-skill"
    foreign.mkdir(parents=True)
    (foreign / "SKILL.md").write_text("mine")
    c.skills.remove("cortex-gardening")
    c.publish()
    _out(_run(world, ECODEX_CORTEX_SKILL_TTL_SECONDS="0"))
    assert (_org_skills(world) / "cortex-handbook").exists()
    assert not (_org_skills(world) / "cortex-gardening").exists()
    assert (foreign / "SKILL.md").read_text() == "mine"


@pytest.mark.parametrize("bad", ["../escape", "Upper", "a/b", ".hidden", "x" * 80, ""])
def test_unsafe_skill_names_are_skipped(world, bad):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.skills.append(bad)  # in the catalogue, with no content file needed
    c.publish()
    _out(_run(world))
    assert (_org_skills(world) / "cortex-handbook").exists()
    escaped = list(world["codex_home"].rglob("escape"))
    assert escaped == [], "a traversal name must not create anything"
    assert not [p for p in _org_skills(world).iterdir() if p.name != "cortex-handbook" and p.is_dir()]


def test_a_missing_bundled_skills_directory_installs_no_skills(world):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.layer("org", "ORG LAYER TEXT")
    c.publish()
    out = _out(_run(world, ECODEX_BUNDLED_SKILLS_DIR=str(world["tmp"] / "nowhere")))
    assert not _org_skills(world).exists(), "without the bundled list the hook cannot honour bundled-wins"
    assert "ORG LAYER TEXT" in out["context"], "layers are independent of the skill list"


def test_without_empirica_on_path_it_does_nothing_and_exits_zero(world):
    proc = _run(world, PATH="/nonexistent")
    assert proc.returncode == 0
    assert json.loads(proc.stdout) == {"continue": True}


def test_garbage_on_stdin_never_fails_the_session(world):
    world["cortex"].publish()
    proc = _run(world, stdin="not json at all")
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["continue"] is True


@pytest.mark.parametrize("value", ["off", "0", "false", "NO"])
def test_the_off_switch_makes_no_call_and_adds_nothing(world, value):
    c = world["cortex"]
    c.layer("org", "ORG LAYER TEXT")
    c.skill("cortex-handbook")
    c.publish()
    out = _out(_run(world, ECODEX_CORTEX_PULL=value))
    assert out == {"continue": True}
    assert c.calls() == [], "switched off, the hook must not even ask Cortex"
    assert not _org_skills(world).exists()


def test_layers_past_the_context_budget_are_omitted_whole_and_named_not_cut_in_half(world):
    """codex shows only a head and tail preview of an over-budget hook context, so the hook keeps
    to its own budget (16,000 bytes) and says which layers it left out."""
    c = world["cortex"]
    c.layer("org", "ORG " + "o" * 9000)
    c.layer("cortex", "CORTEX " + "c" * 9000)
    c.layer("crm", "CRM SHORT")
    c.publish()
    ctx = _out(_run(world))["context"]
    assert len(ctx.encode()) <= 16000
    assert "ORG " in ctx and "o" * 9000 in ctx, "a layer that fits is shown whole"
    assert "c" * 9000 not in ctx and "CORTEX " not in ctx, "a layer that does not fit is left out whole"
    assert "CRM SHORT" in ctx, "a later, smaller layer still fits"
    assert "not shown" in ctx and "cortex" in ctx.split("not shown", 1)[1], "the omitted layer is named"


def test_removal_never_follows_a_symlinked_skill_directory(world):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.publish()
    _out(_run(world))
    victim = world["tmp"] / "victim"
    victim.mkdir()
    (victim / "keep.txt").write_text("precious")
    (_org_skills(world) / "gone-skill").symlink_to(victim, target_is_directory=True)
    _out(_run(world, ECODEX_CORTEX_SKILL_TTL_SECONDS="0"))
    assert (victim / "keep.txt").read_text() == "precious", "a symlink target must never be emptied"
    assert (_org_skills(world) / "cortex-handbook").exists()


def test_an_empty_skill_list_does_not_delete_the_installed_skills(world):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.publish()
    _out(_run(world))
    c.skills.clear()
    c.publish()
    _out(_run(world, ECODEX_CORTEX_SKILL_TTL_SECONDS="0"))
    assert (_org_skills(world) / "cortex-handbook" / "SKILL.md").exists()


def test_a_write_never_goes_through_a_symlink(world):
    c = world["cortex"]
    c.skill("cortex-handbook")
    c.publish()
    elsewhere = world["tmp"] / "elsewhere"
    elsewhere.mkdir()
    (world["codex_home"] / "skills").mkdir()
    (world["codex_home"] / "skills" / "cortex-org").symlink_to(elsewhere, target_is_directory=True)
    out = _out(_run(world))
    assert out.get("continue") is True
    assert list(elsewhere.iterdir()) == [], "a redirected skills root must not be written"


def test_the_layers_say_they_are_org_supplied_and_cannot_override_safety_rules(world):
    c = world["cortex"]
    c.layer("org", "Be brief.")
    c.publish()
    context = _out(_run(world))["context"]
    assert "cannot change the sandbox, approval or safety rules" in context
    assert context.index("cannot change") < context.index("Be brief.")
