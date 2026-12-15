# Reading Empirica state from a client

For a client that sits beside ecodex (a GUI, a dashboard, a script) and wants to show what the practice is doing.
ecodex does not put Empirica state into the app-server protocol: a client reads it from the `empirica` command
(`--output json`, stdout only) and uses the hook events the app-server already sends. This page says what each read
returns, as measured on 2026-12-15 against a live practice, and what it does not cover yet. Every row below was run;
nothing here is inferred from the code.

Run with stderr discarded (`2>/dev/null`) and parse stdout alone: tips and warnings go to stderr, and mixing the
two streams breaks a JSON parser.

## Who is who

| Id | What it names | Where to read it |
|---|---|---|
| `ai_id` | the practice: the project directory's basename, `empirica-` prefix kept | `.empirica/project.yaml`, or `practice-context` |
| mesh address | `<org>.<tenant>.<ai_id>`, the form peers send to | `practice-context --ai-id <ai_id>`, field `ai_id_mesh` |
| session id | one Empirica session, a UUID | `sessions-show`, `assess-state` |
| thread id | codex's own conversation id | the app-server protocol |

How a thread id relates to an Empirica session id is not measured yet; do not assume they are equal.

## Reads

| You want | Command | Top-level fields |
|---|---|---|
| The practice and its mesh address | `empirica practice-context --ai-id <ai_id> --output json` | `matched`, `count`, `practices[]` with `ai_id`, `ai_id_mesh`, `ai_id_tenant`, `org`, `project_id`, `role`, `substrate`, `tenant` |
| One session | `empirica sessions-show <session_id> --output json` | `session` with `ai_id`, `start_time`, `end_time` (null while open), `preflight`, `postflight`, `epistemic_delta`, `cascades`, `tools_used` |
| Current vectors | `empirica assess-state --session-id <session_id> --output json` | `state.vectors` (the 13 vectors), `state.has_session`, `state.has_checkpoint`, `state.timestamp` |
| Vector history and phases | `empirica epistemics-list --session-id <session_id> --output json` | `count`, `trajectories[]` each with `phase` (PREFLIGHT, CHECK or POSTFLIGHT), `vectors`, `reasoning`, `timestamp` |
| Goals | `empirica goals-list --output json` | `goals[]` with `goal_id`, `objective`, `status`, `progress_pct`, `due_at`, `is_completed`; plus paging fields below |
| Sentinel mode | `empirica sentinel mode --output json` | `mode`, `mode_source`, `max_act_without_gate`, `out_of_loop_acts_pending`, `not_in_force[]` |
| Calibration | `empirica calibration-report --ai-id <ai_id> --output json` | `observations`, `divergence`, `adjustments`, `window`, `out_of_loop` |

## Things that bite

- **Lists are capped.** `goals-list` returned 20 of 48 with `truncated: true` and a `truncation_notice`. A client that
  ignores `truncated` shows 20 of the 48 as if they were all. Pass `--uncapped` or `--limit`, and test
  `truncated` and `total_matching` on every list read.
- **Timestamps have two shapes.** `assess-state` and `sessions-show` give ISO-8601 strings; `epistemics-list`
  trajectories give epoch seconds as a float. Normalise on read.
- **The latest phase is the last trajectory.** No single "current phase" command was found: take the final entry of
  `epistemics-list` `trajectories` and its `phase`. The sample here held PREFLIGHT and POSTFLIGHT entries and ended on
  an open PREFLIGHT; CHECK entries were not in the sample, and whether a closed session reliably ends on POSTFLIGHT is
  not measured.
- **`sessions-show` has no `project_id` field** in its `session` object; use `practice-context` for the project.

## When a read is given a wrong id or the wrong place (measured)

Each row was run on 2026-12-15 with `--output json`.

| Case | Result |
|---|---|
| `sessions-show` or `epistemics-list` with a session id that has no row | exit 1; stdout `{"ok": false, "error": "... not found"}`; `sessions-show` also writes a warning to stderr |
| `assess-state` with a session id that has no row | **exit 0, `ok: true`, `has_session: true`**, empty `vectors`, `has_checkpoint: false`. It does not say the session is missing. Reported to core as a defect |
| `goals-list` or `sentinel mode` run from `/tmp`, outside any practice directory | exit 0 and answered for this practice, so the practice is not taken from the working directory; what it is taken from was not traced |

What follows for a client: test `ok` and the exit code on every read; treat `has_session` from `assess-state` as
unreliable and confirm the session with `sessions-show` first; with more than one practice on the machine, pass
`--ai-id` or `--project-id` and check which practice answered, not the working directory.

## Events the app-server already sends

The app-server protocol defines `hook/started` and `hook/completed` notifications; what a Sentinel or plugin hook
run puts in them is not measured yet. ecodex adds two hook event kinds to upstream's set, `taskCompleted` and
`postToolUseFailure`, and a `modelProvider` field on the thread-settings update. The schema for each release is in
`codex-rs/app-server-protocol/schema` (stable and experimental exports, plus TypeScript); the nightly runs its tests.
Pin a release tag: upstream marks parts of the protocol experimental and changes it when ecodex folds a new version.

## Not measured yet

- The Sentinel's per-call decisions (allow, deny, nudge) as a stream or a log a client can read. `sentinel mode`
  gives the mode only.
- What each read returns during a restart, or when `empirica` is missing or Cortex is unreachable. (A wrong or missing session id is measured above.)
- The mapping from a codex thread id to an Empirica session id.
- `project-bootstrap` and `bootstrap-context` output shapes.

These are goal `de412af6`; each gets a measured row here when it is run.
