# Reading Empirica state from a client

For a client that sits beside ecodex (a GUI, a dashboard, a script) and wants to show what the practice is doing.
ecodex does not put Empirica state into the app-server protocol: a client reads it from the `empirica` command
(`--output json`, stdout only) and uses the hook events the app-server already sends. This page says what each read
returns, as measured on 2026-12-15 against a live practice (the unknown-session row re-run on 2026-12-18 against core 1.19.2),
and what it does not cover yet. Every row below was run; nothing here is inferred from the code. Where a row says
core confirmed something, that part is core's word, not a measurement.

Run with stderr discarded (`2>/dev/null`) and parse stdout alone: tips and warnings go to stderr, and mixing the
two streams breaks a JSON parser.

## Who is who

| Id | What it names | Where to read it |
|---|---|---|
| `ai_id` | the practice: the project directory's basename, `empirica-` prefix kept | `.empirica/project.yaml`, or `practice-context` |
| mesh address | `<org>.<tenant>.<ai_id>`, the form peers send to | `practice-context --ai-id <ai_id>`, field `ai_id_mesh` |
| session id | one Empirica session, a UUID | `sessions-show`, `assess-state` |
| thread id | codex's own conversation id | the app-server protocol |

A thread id and an Empirica session id are different ids; see the mapping below.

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

## Choosing the practice (measured)

A read answers for one practice, and the practice is not taken from the working directory. When a read cannot find
one, its error lists what it tried, in this order: the `EMPIRICA_SESSION_DB` variable, the instance context's
project, the git root of the working directory, the workspace registry, then `<git root>/.empirica/sessions/sessions.db`.
Core confirmed the instance-context rule is by design.

Run on 2026-12-15 from `/tmp`, detached (`setsid`, no terminal, stdin null):

| Environment | `goals-list` |
|---|---|
| normal | answered for this practice (48 goals) |
| `EMPIRICA_INSTANCE_ID` unset | the same |
| every variable cleared except `HOME` and `PATH` | the same: something other than the working directory and that variable still pointed at this practice; what was not traced |
| a fresh empty `HOME`, nothing set | exit 1, `ok: false`, an error listing the five places it tried |
| fresh empty `HOME`, **`EMPIRICA_SESSION_DB=<practice>/.empirica/sessions/sessions.db`** | answered for this practice: `--uncapped` gave all 48, `sessions-show` found its sessions |

So a client that must read one named practice sets `EMPIRICA_SESSION_DB` to that practice's database file. That is the
only way measured to get the same answer whatever the environment. Without it the answer depends on state the client
does not control.

## When a read is given a wrong id or no practice (measured)

| Case | Result |
|---|---|
| `sessions-show` or `epistemics-list` with a session id that has no row | exit 1; stdout `{"ok": false, "error": "... not found"}`; `sessions-show` also writes a warning to stderr |
| any read when no practice can be found | exit 1; stdout `{"ok": false, "error": "...Cannot determine sessions.db path. Tried: ..."}` |
| `assess-state` with a session id that has no row | core 1.19.2: **exit 1, `ok: false`, `error: "session ... not found"`** (re-run 2026-12-18). Before 1.19 it answered exit 0, `ok: true`, `has_session: true` with empty `vectors`; core fixed that, so on core 1.19 or newer test `ok` and the exit code |

What follows for a client: test `ok` and the exit code on every read; on a core older than 1.19, do not trust
`has_session` from `assess-state` and confirm a session with `sessions-show` instead; set `EMPIRICA_SESSION_DB`.

## Mapping a codex thread to an Empirica session (measured once)

Measured on 2026-12-15 with one `ecodex exec` run in an isolated home and project. The thread id is the one `exec`
prints as `session id:`; it is also the suffix of the rollout file `$CODEX_HOME/sessions/YYYY/MM/DD/rollout-<time>-<id>.jsonl`.

| Where | What it holds |
|---|---|
| `~/.empirica/active_session_<thread id>` | `{"session_id": <Empirica session id>, "project_path": ..., "ai_id": ...}` |
| `~/.empirica/instance_projects/<thread id>.json` | `project_path`, `tty_key` and related fields |
| `<project_path>/.empirica/sessions/sessions.db` | the session row: `session_id`, `ai_id`, `start_time` |

So a client that knows a thread id reads `active_session_<thread id>`, takes `session_id` and `project_path`, and then
reads with `EMPIRICA_SESSION_DB=<project_path>/.empirica/sessions/sessions.db`. The session's `ai_id` is the
project's `ai_id`; in the run it was the directory name because the project had no `ai_id` of its own.

Two cautions. These files are core's internal state: whether outside readers may rely on their layout has been asked
of core and is not answered yet, so treat this as measured, not promised. And one `exec` run is all that was
measured: an interactive session, a resume and a fork may differ.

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
- The thread-to-session mapping for an interactive session, a resume or a fork (only `ecodex exec` was run).
- `project-bootstrap` and `bootstrap-context` output shapes.

These are goal `de412af6`; each gets a measured row here when it is run.
