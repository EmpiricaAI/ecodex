# codex-empirica-plugin — Skills

The empirica plugin registers a curated skill set with codex. Skills are loaded
from `./skills/`, which the manifest's `skills` field points at, and are compiled
into the plugin binary, so every ecodex release ships the set it was built with.

## Registered skills

Twenty-three skills, in three groups. Seven are **synced**: copied from the
Claude Code empirica plugin by `scripts/setup-codex.py` with a small rewrite
(`AskUserQuestion` becomes `request_user_input`), never edited here. Fourteen are
**forks**: vendored once and adapted in place for a model-agnostic host, so edits
here are durable (`eat-the-broccoli` is carried nearly verbatim because its
catalog is written for any host). `diagnose` and `onboard` are ecodex's own.

| Skill | Pinned | Group | Purpose |
|---|---|---|---|
| `epistemic-transaction` | yes | fork | Plan multi-step work as measured PREFLIGHT→CHECK→POSTFLIGHT transactions |
| `epistemic-persistence-protocol` | yes | fork | Hold positions under pushback with calibrated backbone |
| `empirica-constitution` | | fork | Index: routes each moment to the Empirica skill that covers it, plus recovery steps when the machinery breaks |
| `artifact-graph` | | fork | Typing, connecting and retracting artifacts: type collapse, split before you log, provenance and visibility, orphans, the cognitive immune system |
| `practice-model` | | fork | Which practice work belongs to: `--project-id`, remote or client machines, the entity registry, practice versus repository |
| `authoring-guidance` | | fork | Where guidance belongs (tool, skill or prompt) and the rules for writing it |
| `code-audit` | | fork | Structured code-quality investigation producing Empirica artifacts |
| `code-docs-align` | | fork | Verify docs, docstrings, comments and ref-docs match the code |
| `dispatch-agent` | | fork | Spawn subagents with inherited Empirica context |
| `eat-the-broccoli` | | fork | Quality sweep: deterministic tooling plus a pattern catalog for failures that pass every test |
| `pre-publish` | | fork | Ordered gates before a push, tag or release: scope, deterministic tier, independent sweep with every finding traced, hot path, gaps, CI on the exact commit, cut and verify |
| `forecast` | | fork | Turn "what comes next" into graded predictions: evidence kind, capped confidence, at most three questions with predicted answers, planned goals only after the user confirms, and gardening of past predictions |
| `ewm-interview` | | fork | Interview the user to generate `workflow-protocol.yaml` |
| `render` | | fork | Render markdown with ASCII diagrams to themed SVG via mdview |
| `reporting-discipline` | | synced | Turn finished work into done/next bullets keyed to goals, with predicted answers for what waits on the user; names the four ways replies grow back |
| `epistemic-gardening` | | synced | De-weed the artifact graph so retrieval surfaces what is live: resolve stale and superseded findings, close answered unknowns, verify or drop assumptions, archive done goals and stale sources, prune dangling edges |
| `pre-action-grounding` | | synced | For a task whose why or done-condition was not volunteered: derive what must be true for done to be checkable, investigate before asking, grade each load-bearing item read, ran, retrieved or assumed |
| `capability-review` | | synced | Tour what Empirica provides, measure what is used, and propose what to make prominent, teach or retire |
| `graph-harvest` | | synced | Turn decisions, assumptions, unknowns and findings that already exist in documents, past conversations, code or designs into typed, linked artifacts |
| `architecture-review` | | synced | Stress-test a proposed or existing system architecture: scalability bottlenecks, single points of failure, security gaps, cost traps and operational blind spots, ranked by blast radius |
| `source-show` | | synced | Show, open, send or share a source or artifact (`empirica source-show --to pane\|browser\|phone\|auto`); covers local items, a missing pane and a seat with only the Cortex connector |
| `diagnose` | | ecodex | Run `empirica diagnose --frontend ecodex` (plugin install, hooks, Sentinel, statusline, translator, providers) and triage each failure with the user |
| `onboard` | | ecodex | First-run orchestrator: composes `empirica diagnose --frontend ecodex`, `empirica onboard --ai-id` and ecodex's self-provisioning, then covers what diagnose does not — local model-server probe, model-metadata check, model smoke test, plain-vs-ecosystem mode, per-project practice setup, sandbox network check |

`pre-publish` carries two reference files beside its `SKILL.md`:
`references/sweep-brief.md`, the brief each read-only reviewer gets, and
`references/ecodex-release.md`, ecodex's own release procedure. For any other
project the skill tells the model to use that project's release doc instead.

## Format

Each skill is a directory under `skills/` containing a `SKILL.md` file with YAML
frontmatter, plus any files its body refers to by relative path:

```markdown
---
name: <skill-id>
description: "<when to use this skill — the trigger conditions>"
pinned: <bool>            # optional; default false
metadata:
  short-description: "<one-line summary>"   # optional
---

# Skill Title

<skill body — instructions, examples, references>
```

The loader (`codex-rs/ext/skills/src/loader/host.rs`, fields on
`codex-rs/skills/src/model.rs::SkillMetadata`) parses `name`, `description`,
`metadata.short-description`, and `pinned`. `name` is capped at 64 characters and
`description` at 1024 (`codex-rs/skills/src/interface.rs`); the description is what
the skills catalog shows the model every turn, so it carries the trigger phrases.

- **`pinned: true`** marks a *framework* skill: session-wide standing policy
  rather than a per-task tool. The body is **not** auto-injected — the skills
  catalog prompt tells the model to read framework `SKILL.md` files early and
  re-read them after a compaction, and anything that must always be present
  rides in codex's native `AGENTS.md` channel (the reminder block the plugin
  seeds). Earlier ecodex builds re-injected pinned bodies each context window;
  that stopped when upstream removed its skill-injection mechanism. Default is
  `false` (progressive disclosure).

A `version:` field is **not** consumed by the loader — including one is
harmless but ignored.

This format is identical to Claude Code's skill format and to codex's bundled
samples (`codex-rs/skills/src/assets/samples/`). No translation between hosts.

## Manifest registration

`manifest.json` references the directory:

```json
{
  "skills": "./skills"
}
```

Codex discovers each subdirectory's `SKILL.md` and registers it as a callable
skill scoped to the plugin's namespace, which is the manifest `name` verbatim:
`empirica@empiricaAI:<skill-name>` (`codex-rs/core-plugins/src/loader.rs` sets
the namespace, `ext/skills/src/loader/namespace.rs` qualifies the name).

The directory is embedded at build time and written into the plugin cache on the
first session start after an upgrade. A skill edited in the repo therefore reaches
a running install only through a new build; sessions already running keep the
copy they loaded.

## Source of truth and sync

`scripts/setup-codex.py` holds one table, `SKILLS`, that classifies **every**
skill in empirica's open plugin:

- **sync**: vendored from empirica with `transform_skill` on every run. Do not
  edit the copy here; change the transform or the table.
- **fork**: vendored once and hand-maintained. The script never overwrites a
  fork. It prints how many lines each fork differs from empirica's current copy
  ("fork drift"), which is information, not a failure: merge what is worth
  merging by hand.
- **skip**: not bundled, and the entry carries the reason.

`python3 scripts/setup-codex.py --check-skills` is the gate, and CI runs it
against the pinned empirica checkout. It fails when empirica has a skill the
table does not classify (so a new upstream skill needs a decision), when the
table lists a skill empirica no longer has, when a sync or fork skill is missing
from `skills/`, or when a skip skill is bundled anyway. `diagnose` and `onboard`
have no upstream counterpart and are listed in `ECODEX_ONLY_SKILLS`.

To take a new empirica skill: add it to `SKILLS` as `sync` (clean, or only
`AskUserQuestion` to rewrite), `fork` (needs adapting by hand) or `skip` (with
the reason), run the script with `--apply`, and clear what the de-Claude scan
flags. A phrase that names Claude Code accurately goes in the script's allow
list, lowercased, because the scan compares lowercased lines.

Two forks keep local files: `pre-publish` has `references/ecodex-release.md`,
which has no upstream counterpart, and `eat-the-broccoli` carries a vendor
notice at its top listing the adaptations a copy must re-apply. Empirica's
per-skill `README.md` files are for humans and are not vendored.

## Not included

Skipped on purpose, with the reasons recorded in `SKILLS`:

| Skill | Why |
|---|---|
| `inbox-listener` | Arms a Monitor-based listener; ecodex's native ntfy listener replaces it |
| `loop-cron` | Drives `/loop` and `CronCreate`, which codex does not have |
| `services-auditor` | Schedules itself with `/loop`; the scan is `empirica scan --explain` |
| `agent-pipeline` | Ships scripts and prompts for tiered Agent-tool runs; not run under codex's `spawn_agent` |
| `agent-review` | Reads Claude Code transcripts and ships scripts; needs a codex port |
| `epistemic-editing` | Ships a `galley.py` renderer and config; not run under codex |
| `message-cleanup`, `services-audit-cron` | Removed from core in 1.18 (the first is now `empirica message-cleanup`) |

The mailbox send and poll skills belong to Cortex's bundle, not empirica's open
plugin; asking Cortex to ship them to ecodex seats is an open request.
