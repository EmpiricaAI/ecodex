# Changelog

All notable ecodex-specific changes are documented here. ecodex is a fork of [openai/codex](https://github.com/openai/codex); upstream codex changes are tracked at the [openai/codex releases](https://github.com/openai/codex/releases) page.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and version numbers follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

`scripts/release.sh` rolls the [Unreleased] section under a new version stamp on each release. Add entries to [Unreleased] as you ship; the release script promotes them.

## [Unreleased]

### Added
- **A tool call with a mistyped name now names the nearest tool.** A model that calls `update_pln` used to get a bare `unsupported call: update_pln` and often retried it; the reply now ends with ``Did you mean `update_plan`?`` when a registered tool in the same namespace is a near miss, and is unchanged when none is.

## [0.177.5] - 2026-12-18

### Added
- **A startup warning for config keys codex ignores.** A misspelled key in `config.toml` (`sandbox_modee`, `features.shell_tol`, `tui.status_lines`) used to be dropped without a word. Each one now gets a warning with its line number and the nearest valid name, in the terminal UI and in `exec`. It never fails the run, shows at most five lines plus a count, and leaves upstream's `--strict-config` as it was.
- **A warning when a tool is dropped because its name is already taken.** A client-supplied tool with a name another tool already has (for example one called `update_plan`) was silently ignored. The user now sees one warning per thread naming the tool, saying the first registration is used, and how to turn it into a hard failure (`features.tool_registry.error_on_tool_collisions = true`). The turn still runs.

- **Your organisation's Cortex skills and prompt layers at session start.** A new SessionStart hook runs `empirica skill-fetch --cortex` (empirica core 1.19.0 or newer, signed in to Cortex) and adds the org's prompt layers after ecodex's own prompt, under a header saying they are organisation-supplied and cannot change the sandbox, approval or safety rules. Org skills install under `$CODEX_HOME/skills/cortex-org/`; a bundled ecodex skill of the same name wins. Layers cost about 1.7k tokens a session; `ECODEX_CORTEX_PULL=off` turns the hook off. With Cortex unreachable or signed out, the cache answers (delete `~/.empirica/ecodex-cortex` to clear it) and the session starts as before. The checksum it verifies comes from Cortex's own catalogue, so it catches corruption, not a malicious org.

### Changed
- **Empirica core 1.19.2 hooks** are bundled; run empirica 1.19.2 or later with them.
- **The nightly gates the codex-core integration suite.** It was informational and had decayed from 19 to 128 failing tests unseen. Seven tests are excluded by exact name while their causes are unknown (six `network_approval` tests that fail in CI and locally, and one managed-approval test that flakes in CI), with a goal each; any other failure fails the nightly. CI only, no change to the shipped binary.

### Fixed
- The bundled `epistemic-gardening` skill told the model to load `/cortex-mailbox-send`, a skill ecodex does not bundle; it now names the `cortex_collab` tool.

## [0.177.4] - 2026-12-15

### Changed
- **Folded upstream codex 0.177.4** into ecodex, with ecodex's additions carried onto upstream's new shapes.
- **Empirica core 1.18.9 hooks** are bundled: a finished subagent's transcript is registered as a local source to triage instead of being logged as findings (`subagents.capture` in `.empirica/project.yaml`), and artifacts default to local visibility. Run empirica 1.18.9 or later with them.

## [0.175.0] - 2026-12-12

### Changed
- **Folded upstream codex 0.175.0** into ecodex, with ecodex's additions carried onto upstream's new shapes.
- **Empirica core 1.18.5 hooks** are bundled; run empirica 1.18.5 or later with them. Core 1.18 removed a set of deprecated command names and two skills; ecodex ran none of the commands.
- **Seven more of Empirica's skills are bundled: `reporting-discipline`, `epistemic-gardening`, `pre-action-grounding`, `capability-review`, `graph-harvest`, `architecture-review` and `source-show`.** `scripts/setup-codex.py` now classifies every skill in Empirica's open plugin as synced, hand-maintained or skipped with a reason, rewrites the synced ones for Codex, and `--check-skills` (run in CI) fails when Empirica adds a skill nobody has classified. Five skills stay out because they depend on Claude Code's `/loop`, a Monitor listener or its transcripts, and three more ship scripts not yet run under codex; the reasons are in the table and in `docs/ecodex/api/skills.md`.
- **The base prompt teaches what the Sentinel enforces.** It now says how to carry a goal into a transaction (list it in `goal_ids` at PREFLIGHT), that planned work should have a due date, and what discipline mode lets run outside a transaction and what still needs one. The gate already behaved this way; the model was not told.

## [0.174.1] - 2026-12-10

### Security
- **Dependency fixes for advisories published since 0.174.0.** `serde_json` 1.0.157 (three advisories, one a stack overflow on untrusted JSON), `tar` 0.4.46 (a PAX header desynchronisation), and `cmov` 0.5.4 (wrong results on 64-bit ARM, reached through plugin zip handling). Upstream codex's 0.175.0 still carries the older versions.
- **One advisory is accepted for now:** `aws-smithy-json` (a denial of service from a hostile AWS JSON response, in Bedrock credential handling). Its fix needs a newer `aws-config`, which conflicts with a pinned `rand` patch today.

### Fixed
- **The curated `/model` picks stay in the picker when the session's provider refreshes its list.** They were added once at startup, and a refresh replaced the list with the provider's own, so the picks disappeared the first time the picker loaded models. A list for another provider is still that provider's own.
- **Switching provider mid-session keeps the session's context.** The client built for the new provider started without the rollout budget, the executed-tool recorder, the event sender, the prompt-cache key and response headers, and the thread's required cyber-access programs, so budget checks and tool-call recording stopped after the switch and a required cyber-access program was no longer enforced. All of it now carries over from the current client, except the API-key cyber-access policy, which is worked out again for the new provider. A thread with a required cyber-access program keeps requiring it after a switch, so on such a thread a provider that sends none is refused, and so are the calls that cannot send one at all (realtime start and memory summaries), as on the first provider.

## [0.174.0] - 2026-12-04

### Changed
- **Folded upstream codex 0.174.0** (through 0.173.0) into ecodex, with ecodex's additions carried onto upstream's new shapes.
- **The curated `/model` picks** are added to the session's provider catalog, and no longer to the list of a remote server too old to report its provider, which could not serve their routes. A list refreshed from the provider still replaces them, as before.
- **Empirica core 1.17.21 hooks** are bundled; run empirica 1.17.21 or later with them. Prompts that ask for work to be carried out ("go ahead", "continue", "release …") are now more often recognised as planned work and ask for a PREFLIGHT.

### Fixed
- **A read-only-only requirement no longer blocks switching to read-only when a plugin declares writable roots.** Since 0.170.1, a permission profile chosen mid-session was re-extended with the plugins' roots, which made a read-only profile count as `workspace-write`, so a managed `allowed_sandbox_modes` of read-only refused the switch. As at startup, the plugin roots are now dropped with a warning and the chosen profile applies.

## [0.172.0] - 2026-12-01

### Changed
- **Empirica hooks re-vendored from core 1.17.20** (`ba5e6160e142`; CI's empirica-core pin moves to it; seven vendored files and the manifest change across 1.17.19 and 1.17.20). It carries core's fixes for three findings from ecodex's 0.170.1 review. In discipline mode, `source-add --visibility shared` or `public` is now treated as a change, since it registers on Cortex at call time. A prompt's plan, spec or implementation words no longer count when they are part of a file name (`plan.md`, `specs/README`); a prompt that only mentions a plan still loses the out-of-loop budget. A null prompt or invalid input no longer crashes the context tracker.

### Fixed
- **Closing a session or failing to start one now stops the mesh listener and armed monitors first.** A failure after the mesh listener started (initial MCP runtime, inherited items, rollout materialization) returned without stopping it, leaking the listener and its session; shutdown also stopped tasks before the sources of new work.
- **`workspace_write_git` keeps each extra writable root's own `.git` and `.codex` read-only** again, as upstream 0.172 does; `writable_git` still frees only the project's `.git`.

### Changed (behaviour)
- **The `monitor` tool is registered whether or not the turn has an execution environment.** It never used the environment (it spawns through the session), and gating it changed the tool set while an environment attached, which upstream keeps stable and which re-declared code mode's `exec` description on each toggle.
- **TaskCompleted now fires on the completion paths upstream 0.172 added** (a budget-stopped turn), once per turn and only when no Stop hook stopped it.
- **Plugin writable roots are re-applied when a permission profile is chosen mid-session** (carried from 0.170.1).

## [0.170.3] - 2026-12-01

### Security
- **A symlinked `.git` can no longer extend `writable_git` into another repository.** `.git` is writable under that grant, so an agent could replace it with a symlink to another checkout's pointer file, whose back-pointer then satisfied the 0.170.1 containment check and granted writes to that repository's git state (its `hooks/` and `config` too when the target was a `--separate-git-dir` repository). The expansion now requires `.git` to be a regular file. The exposure was in 0.170.1 and 0.170.2, and only affects sessions that turn `writable_git` on.

## [0.170.2] - 2026-11-27

### Fixed
- **An `openai` entry that only sets `model_catalog_url` loads again.** Overriding the built-in OpenAI provider's catalog URL (`[model_providers.openai]` with just `model_catalog_url`), which upstream documents, was rejected at config load with "reserved built-in provider IDs: `openai`" since 0.170.0. ecodex's `supports_openai_builtin_tools` is `true` when omitted but `false` in the struct's default, so the entry never matched the one thing the check allows. Any other change to the `openai` provider, including switching that flag off, is still rejected. Three tests pin both directions, and the nightly runs them.

## [0.170.1] - 2026-11-26

### Changed
- **Empirica hooks re-vendored from core 1.17.17** (`b519d52084cc`; CI's empirica-core pin moves to it; three vendored files change). In discipline mode the artifact and workflow verbs (`note`, every `*-log`, `goals-create`/`-add-task`/`-complete-task`/`-complete`, the transaction verbs, `resolve-`/`update-artifacts`, `source-add`, `lesson-create`, `mailbox reply`/`archive`) now run outside a transaction even beside other statements on one line, unless an option makes them do more than record. A prompt now counts as planned work, which gets no out-of-loop budget, only when it uses the words plan, spec or implement (or asks to break work down or for a multi-step approach); Empirica's own vocabulary (transaction, preflight, artifact) no longer triggers it. The words count wherever they appear, so a prompt that only mentions a plan still loses the budget.

### Fixed
- **Plugin writable roots survive a mid-session permission change again.** In 0.170.0, choosing a permission profile mid-session (`/permissions`) dropped the writable roots the enabled plugins declared at startup, so the empirica plugin could no longer write `~/.empirica` for the rest of the session. The profile change now re-applies them as startup does. The nightly now gates on ecodex's own tests inside upstream crates (plugin writable roots, the ntfy listener, `writable_git`), which no job ran before.
- **`writable_git` works in linked git worktrees again.** In 0.170.0 a session started in a linked worktree with `writable_git = true` could not write the worktree's git state, so `git add` and `git commit` were refused by the sandbox. Upstream 0.170.0 moved write checks onto a new local matcher, and the fold left ecodex's worktree expansion (the per-worktree gitdir and the shared common git dir, with `config`, `hooks`, `HEAD`, `info`, `modules` and sibling worktrees kept read-only) outside it. The matcher now carries the expansion. CI runs `codex-protocol`'s `writable_git` tests, which no job ran before.

### Security
- **`writable_git` follows a `.git` pointer only to this checkout's own git state.** The pointer file, the worktree gitdir's `commondir` and its back-pointers are all writable under the `writable_git` grant itself, and ecodex followed them without checking: rewriting one to name `$HOME` or `/` made that directory writable for the session (since 0.147.2 for the sandbox's writable roots, and since this release's worktree fix for the write checks too). The expansion now requires git's own layout and a back-reference to this checkout: a linked worktree's gitdir at `<common>/worktrees/<name>` whose `gitdir` file names this `.git`, or a submodule gitdir whose `core.worktree` names this checkout. Otherwise it grants nothing. The read-only carve-outs in the shared common dir (`hooks`, `config`, `HEAD`, `info`, `modules`, sibling worktrees) are now added even when the directory does not exist yet, so a hook cannot be planted in a missing `hooks/`.
- Bumped `url` to 2.5.9 and `cookie` to 0.18.3 for advisories published after 0.170.0 (RUSTSEC-2026-0592, RUSTSEC-2026-0594), and `serde_with` to 3.21 and `cmov` to 0.5.4 for GitHub advisories the RustSec-based audit does not list. All are in-range bumps.

## [0.170.0] - 2026-11-20

### Highlights
- Folded ecodex up to upstream codex **rust-v0.170.0** and re-vendored empirica core hooks to **1.17.15**.
- Resolved twelve shipped-dependency advisories: five fixed by in-range bumps (quinn, zip, libz-sys), six non-reachable `hickory-proto` DNSSEC advisories accepted, four stale accepts pruned.

### Changed
- **Folded upstream codex `rust-v0.170.0`.** The fork is re-based on the latest stable upstream tag. ecodex's divergences are preserved where upstream has no equivalent — the `ArcSwap` provider hot-swap, the `writable_git` sandbox knob, the monitor tool, plugin writable roots, and the `emit_display` turn-item path — while per-tool MCP session approval, which upstream now does itself, follows upstream. `codex-rs/UPSTREAM_SYNC_TAG` moves to `rust-v0.170.0` so release CI fetches the matching prebuilt code-mode host.
- **Empirica hooks re-vendored from core 1.17.15** (`5190f7f231c1`; CI's empirica-core pin moves to it; five vendored files change). Beyond the 1.16.0 → 1.17.x work this carries the sentinel gate's reader fix — display-only sqlite meta commands (`.timer`, `.header`, `.stats`, …) before a `SELECT` no longer gate as writes — and a null-safe local-visibility query in session-init.

### Security
- **Five shipped advisories fixed by in-range dependency bumps** (no manifest change, same locked major): `quinn-proto` 0.11.18 → 0.11.19 (RUSTSEC-2026-0523, -0524), `quinn-udp` 0.5.14 → 0.5.16 and 0.6.1 → 0.6.3 (RUSTSEC-2026-0538), `zip` 9.0.0 → 9.0.5 (RUSTSEC-2026-0548), and `libz-sys` 1.1.29 → 1.1.33 (RUSTSEC-2026-0544, a zlib heap overflow in the `gz*write` path ecodex does not use).
- **Six `hickory-proto` 0.25.2 DNSSEC advisories accepted** (RUSTSEC-2026-0530, -0531, -0532, -0549, -0550, -0551: NSEC/NSEC3 records and off-class records accepted in a nonexistence proof without validation), all fixed only in 0.26.0-beta.1. The crate reaches the binary through `hickory-resolver` 0.25 and upstream's `rama-dns` stack, which no manifest pins, so `cargo update` cannot move it without a 0.26 major bump that is upstream's call. ecodex performs no DNSSEC validation — it is not a validating resolver, and transport security rests on TLS certificate validation, not a DNSSEC nonexistence proof. The four prior hickory accepts (RUSTSEC-2026-0487, -0489, -0490, -0491) are pruned; the advisory database no longer reports them.

## [0.167.2] - 2026-11-12

### Fixed
- **Plugin writable roots survive a permission-profile change.** A profile chosen mid-session (the TUI's `/permissions`, a turn that names a profile) was projected from config without the roots the enabled plugins declare, so from that point the sandbox refused the empirica plugin's writes to `~/.empirica` and the discipline went dark until the next session, while the session still reported the same profile. The session configuration now remembers the roots it was enriched with at startup and the projection re-applies them (a no-op where the new profile already allows them). A test changes the profile with a root-declaring configuration and checks the root stays writable.

### Security
- **Four `hickory-proto` 0.25.2 advisories accepted** (RUSTSEC-2026-0487, 0489, 0490, 0491: panics on malformed SVCB/HTTPS text records and zone-file tokens, and memory amplification from DNS header record counts), all fixed only in 0.26.2. The crate reaches the binary through `hickory-resolver` 0.25 and upstream's `rama-dns` 0.3.0-alpha.4, which neither ecodex nor upstream pins in a manifest, so `cargo update` cannot move it; each entry in `scripts/cargo_audit_accepted.json` says so and is re-checked at every upstream sync. ecodex parses no zone files or SVCB records itself; the resolver serves the HTTP client's lookups.

### Changed
- **Empirica hooks re-vendored from core 1.16.0** (`6f791c9b8b39`; CI's empirica-core pin moves to it; ten vendored files change). Core 1.16.0 budgets `apply_patch` in discipline mode on codex seats: a patch that only adds or updates files inside the practice counts as one small edit outside a transaction, shared with the Edit/Write budget; a patch that deletes or moves a file, names a path outside the practice, a protected file or `..`, carries an environment id, or names no file still needs a transaction, and `apply_patch` run through the shell stays a gated command. Until now every `apply_patch` outside a transaction was refused on a codex seat, so discipline mode's small-edit allowance could not be used from codex at all. Install empirica 1.16.0 or newer to get it; with an older core the hooks keep the old behaviour. Checked by driving the vendored gate with codex payloads under a fresh seat session and no transaction: two in-practice adds were budgeted ("act 1 of 3", "act 2 of 3"), a delete and an outside-practice path were refused.
- **The installer sets up `empirica[api]`.** When the empirica CLI is missing, `scripts/install.sh` now installs it with the `[api]` extra, which carries the local mesh server (`empirica serve`) that several practices on one machine use to hand work to each other when no Cortex is configured; without it, `empirica provision-practice` refuses its local-server step. README and `docs/ecodex/INSTALL.md` say the same for the cargo and tarball channels, and INSTALL.md notes what several practices on one machine need: one Qdrant server and one ollama embedding model per machine for retrieval, and that a configured Cortex replaces the local server.
- **The forecast is re-made at 0.167.1.** `docs/ROADMAP.yaml` grades the 0.164.2 forecast: the release-step check of the forecast shipped in 0.167.0; "upstream 0.165 within three days" is dropped (0.165 and 0.166 were skipped, 0.167 followed upstream by four and a half days); the docs-match, permission-roots and graded-code-quality items move to 0.167.2 with lower confidence, as their 0.165 horizons never existed. Four new directions are added with their evidence kind and falsifier: core 1.16 on codex seats within two days of its release, all four binaries within six hours of every tag, upstream stables folded in within a week, and a local decision model scored against the Sentinel. README's What's Coming is re-rendered from it.
- **CI runs the owned-crate clippy gate.** The same gate `scripts/broccoli.sh` runs locally (plugin, translator and `codex-cli`, every target, no warnings) now runs on every push. It would have caught the one thing the 0.167.0 fold-in left in `codex-cli`'s test target: an upstream test that named `UpdateAction::PnpmGlobalLatest`, a package-registry channel ecodex does not have. That test now exercises ecodex's Homebrew channel and checks, as upstream's did, that the update runs from outside the project.
- **Release builds get six hours.** `release.yml`'s build job timeout rises from 180 to 360 minutes, GitHub's maximum: the macOS builds spend most of their time in the final thin-LTO link (v0.164.2 took 124–133 minutes; v0.167.1 ran past 180 on both macOS runners with the compile phase long done, and finished in 2 h 55 and 3 h 05 on the rerun). The v0.167.1 macOS assets came from reruns of `release.yml` against the tag after this change.

## [0.167.1] - 2026-11-10

### Fixed
- **The release binary compiles again.** v0.167.0's `release.yml` build failed on every target: `codex-tui`'s update check (`tui/src/updates.rs`, release-profile-only code under `cfg(not(debug_assertions))`) matched on `UpdateAction` without upstream's new `StandaloneWindows` variant, so the tag's binaries were never produced and no v0.167.0 assets exist. The Windows standalone channel now reads the latest ecodex GitHub release like the other channels. CI's "Check the shipped binary compiles" step now also checks the binary with debug assertions off (`--config 'profile.dev.debug-assertions=false'`), which compiles that code and fails on the missing arm: `cargo check`, `cargo test`, CI and the nightly all compiled the dev profile only. (`cargo check --release` is not used for the gate: on Rust 1.95.0 it stops in `codex-core` with "queries overflow the depth limit" while computing the layout of an async fn body, which the real release build does not hit.)

### Changed
- **Release binaries for macOS build on `macos-15` (arm64) and `macos-15-intel` (x86_64), fetching git dependencies with the system git.** GitHub retired the `macos-14` hosted image on 2026-11-02; the v0.167.0 build had both macOS jobs cancelled at queue time ("The configuration 'macos-14-arm64-us-default' is not supported") while the Linux targets built. The first retry on `macos-15` failed again twice over: cargo's libgit2 could not fetch the `rusty_v8` git dependency's chromium submodule from googlesource on macOS (a dependency new since the 0.167.0 fold-in; Linux was unaffected), and the cross-compiled `x86_64-apple-darwin` job never got an arm64 runner under GitHub's capacity limits. The build step now sets `CARGO_NET_GIT_FETCH_WITH_CLI=true`, and `x86_64-apple-darwin` builds natively on the Intel runner, a separate capacity pool with 4 cores and 14 GB. Labels are pinned rather than `macos-latest`, which now means macOS 26.

## [0.167.0] - 2026-11-10

### Added
- **The plugin records when codex asks a person to approve a call.** `hooks.json` wires `PermissionRequest` to a new ecodex-owned `permission-request.py`, which writes one `permission_request` line to the decision record that empirica core 1.14.22 keeps in `.empirica/decisions.jsonl`. Codex never tells a hook what the person answered, so the script prints nothing and cannot decide for them; core infers approved or denied from what followed in the same turn and marks the answer inferred. With an older or missing core it does nothing. Four tests in `tests/vendored_hooks` cover it.
- **`scripts/setup-codex.py` brings along the new `hooks/lib` files a vendored hook imports.** Until now a new lib file was only listed as "NEW upstream", so a hook that gained an import of it updated and then failed at import on codex seats until someone copied the file by hand (`hook_vintage.py` was the case). The script now reads the imports of every vendored hook with `ast`, follows imports between new lib files, copies exactly those, and reports them under "ADDED because a vendored hook imports them"; every other new upstream file is still only reported, and retired files are still never offered. `scripts/test_setup_codex.py` covers it.
- **README's What's New and What's Coming are generated and checked.** `scripts/readme_sections.py` renders What's New from the newest release's `### Highlights` in this changelog, and What's Coming from `docs/ROADMAP.yaml`, ecodex's forecast of its next directions. It follows empirica core's rules: each direction carries a confidence capped by the kind of evidence behind it and the observation that would prove it wrong, internal ids are refused, and a released forecast changes only through a dated revision. Before it bumps anything, also in `--dry-run`, `release.sh` checks that the README is current and that releasing [Unreleased] renders, then renders both sections for the new version; CI fails a README edited by hand or a forecast changed without a revision.
- **The quality sweep reports to Empirica.** `scripts/broccoli.sh` now writes `.empirica/code_quality.json` (rustfmt, and clippy warnings and errors counted across every owned crate) and `.empirica/test_report.json` (the owned-crate test counts, with what they cover), which empirica core's POSTFLIGHT reads to grade Rust code quality and tests instead of reporting no source. Core reads them from 1.14.18. Only the owned crates' warnings count. Each file is written when its step ends and removed when the step measured nothing, so an earlier pass cannot stand in for a broken run. Clippy keeps its gate (no warnings) but counts to the end instead of stopping at the first crate, and the owned tests run every binary after a failure.
- **A nightly workflow runs what is too slow or too broad for every push.** `.github/workflows/nightly.yml` runs codex-core's integration suite and the codex-tui suite, the upstream suites that see an ecodex patch break upstream behaviour, and `scripts/scoped_cargo_audit.py`, which nothing ran before. The audit fails only on advisories in crates the release ships, and now reads `scripts/cargo_audit_accepted.json`: an advisory ecodex cannot fix on its own (its fix needs an upstream dependency to move a major version) is accepted there with its reason and when to check it again, and an entry the audit no longer reports fails the gate until it is removed. Five are accepted today: crypto-bigint and the zstd crates, which upstream codex has not moved. A release requires the nightly: before it bumps anything, also in `--dry-run`, `release.sh` refuses unless the newest nightly run on HEAD passed (`--force-version`, the post-cut verify path, skips the check).

### Changed
- **Upstream codex rust-v0.167.0 folded in** (454 upstream commits since rust-v0.164.0; `UPSTREAM_SYNC_TAG` and the workspace version move to 0.167.0). ecodex's deltas ride on top as before: the plugin statusline now goes through upstream's `FooterContent`, the routed-provider persistence threads through upstream's new model-defaults helper, the Monitor/ntfy wake trace follows upstream's `WakeOnAgentMessages` branch, and the `rmcp-client` `resources/list` recovery covers upstream's new cancellable request path. Two things changed for users: the standalone update command is now `s=$(curl -fsSL …/install.sh) && eval "$s"`, so a failed download runs nothing (upstream's shape with ecodex's URL), and upstream's new GCP provider carries ecodex's `supports_openai_builtin_tools`.
- **Upstream's tests now spawn the ecodex binary.** `cargo_bin("codex")` resolves to `ecodex` in the one helper every call site uses; on a fresh checkout those tests had been failing because no `codex` binary exists, hidden on long-lived checkouts by a stale one in the target dir.
- **The nightly's tui exclusions** gain `slash_daybreak_custom_provider_requires_capability`, which shares the undebugged Daybreak-availability divergence of the test already excluded.
- **Dependabot's automatic security-update PRs are off for the repo.** They were the only Dependabot activity left (there is no `dependabot.yml`), they targeted upstream trees ecodex does not ship (the npm root, `sdk/python`), and the job failed on every push. GitHub's security alerts stay on, and the shipped-crate gate is unchanged: `security-audit.yml` with `scripts/scoped_cargo_audit.py`, weekly and on every `Cargo.lock` change.
- **The plugin no longer declares an Empirica MCP server.** Core removed `empirica-mcp` (the `empirica` CLI is its one integration surface), so ecodex drops `mcp_servers.json`, the manifest's `mcpServers` entry and the `[plugins."empirica@empiricaAI".mcp_servers.empirica]` block it wrote into new configs. The block was off by default and only ever mattered to a client without a shell; a leftover copy in an existing `config.toml` is ignored (codex applies a plugin's MCP settings only to servers the plugin declares), and the next start removes the old `mcp_servers.json` from the plugin directory. `docs/ecodex/api/mcp.md` is rewritten to say so, and the source installer no longer copies the file.
- **Empirica hooks re-vendored from core 1.14.22** (`cf1cdf86b2fe`; CI's empirica-core pin moves to it). Core 1.14.22 releases the per-call decision record: the hooks write one line per gated call to the practice's `.empirica/decisions.jsonl`, with the command class, a hash of the input, and the outcome on a paired post line, and they load `decision_record.py` from the installed empirica package by file, so it needs no vendoring. A sampled call costs about 12 to 15 ms more and an unsampled call nothing measurable. Install empirica 1.14.22 or newer for the record to be written; with an older core the hooks skip it silently.
- **Empirica hooks re-vendored from core 1.14.21** (`9e56ddaca229`; CI's empirica-core pin moves to it). The session-start hook no longer tells an ecodex session to arm a Claude Code Monitor: it checks the harness, and ecodex already sets `EMPIRICA_HARNESS=codex` for every hook it runs. A new `lib/hook_vintage.py` is vendored with it, so a session started with an installed core older than the hooks says so at startup instead of failing an import at session end (the 1.14.15 failure). Core's `ruling-shape` hook is not vendored: it reads Claude Code's `AskUserQuestion`, which codex does not have. Core's pytest plugin now writes `.empirica/test_report.pytest.json` and no longer replaces the owned-crate report, so `broccoli.sh` and `test-vendored-hooks.sh` run the vendored-hook suite without `-p no:empirica`.
- **Empirica hooks re-vendored from core 1.14.18** (`f262b87f001d`; CI's empirica-core pin moves to it). The Sentinel treats fewer commands as reads: `tmux` only for its list, show and has-session verbs, and git's `--ext-diff`/`--textconv` and man's `-C`/`--config-file`, abbreviated, attached or quoted, as running a program. A CHECK that leaves `know` or `uncertainty` unassessed now passes with an advisory instead of reading the missing value as 0 or 1. The task-completed hook drops the codebase facts API core removed, and the protocol loader says when its poll fails.
- **Empirica hooks re-vendored from core 1.14.16, and checked against core 1.14.17** (`e1903ccc605f`, which changes no vendored file; CI's empirica-core pin moves to it). Core now stores a vector nobody assessed as "not assessed" rather than 0.5 and audited every reader. Of the two vendored scripts that change, the statusline fills a vector the latest CHECK skipped from its last recorded value in the same transaction, so it no longer reads 0%, and session end takes each vector's newest recorded value instead of a default.

### Security
- **Bundled SQLite 3.54, `libsqlite3-sys` 0.37.0 → 0.39.1** (RUSTSEC-2026-0459 / CVE-2026-119375, shipped via `sqlx-sqlite` into every crate that opens the state database). Upstream codex's fix (`2728f99126`) is cherry-picked ahead of the next fold-in: SQLx 0.9.0 refuses `libsqlite3-sys` 0.39, so `sqlx-core` and `sqlx-sqlite` are pinned to the reviewed `transact-rs/sqlx` revision upstream uses until a release includes transact-rs/sqlx#4502, `deny.toml` allows that source, and `codex-state` now asserts at compile time that the bundled SQLite is at least 3.54 (the WAL-reset and WAL page-size fixes). `MODULE.bazel.lock` is left as it was: ecodex does not build with Bazel, and the next fold-in brings upstream's regenerated copy.
- `openssl` 0.10.75 → 0.10.82 and `openssl-sys` 0.9.111 → 0.9.118 in `Cargo.lock` (RUSTSEC-2026-0463, an out-of-bounds write in `aes::unwrap_key`, shipped via `native-tls`).
- **The accept list is empty again.** The five entries recorded on 2026-10-27 (crypto-bigint and the zstd crates) no longer match anything cargo-audit reports as a vulnerability, so the scoped audit was failing them as stale on every nightly since the fold-in; they are removed, and the script's own test now checks that the checked-in list parses and that each entry it carries is complete, instead of requiring it to be non-empty.
- `libz-sys` 1.1.29 → 1.1.31 in `Cargo.lock` (RUSTSEC-2026-0418, shipped via `curl-sys`): its build script printed the build's environment, secrets included, into `target/` when built with `cc` 1.6.0 or later. ecodex's lock has `cc` 1.2.55, so its builds were not exposed; the nightly's scoped audit caught the advisory and is clean again.

## [0.164.2] - 2026-10-25

### Highlights
- **Changing directory and forking into a worktree work again in sessions that load the empirica plugin.** Both were refused since the 0.164 base.
- **Release gates as a skill.** `pre-publish` runs the ordered release sequence, including an independent read-only review of the changes, with ecodex's own release steps beside it.
- **Forecasting as a skill.** `forecast` turns "what comes next" into graded predictions, each with its evidence and the observation that would prove it wrong.
- **A lighter constitution.** The framework skill the model read at every session start shrank from about 3,300 words to an index of about 550; its depth moved to three skills read when needed.
- **Hooks from core 1.14.15.** The memory swap, which lends a session the memory of the project it moves into and restores it on the way back, now works and is off unless `EMPIRICA_MEMORY_SWAP=1` is set. A proposal addressed to several practices now closes when each has acknowledged its part, which replaces Shared Epistemic Records.

### Added
- **`pre-publish` and `eat-the-broccoli` skills** in the bundled plugin. `pre-publish` is the ordered release gate sequence from core (scope, deterministic tier, an independent read-only sweep with one `spawn_agent` subagent per area, every finding traced, hot-path timing, gaps, CI on the exact commit, cut and verify), with `references/ecodex-release.md` carrying ecodex's own cut: the README stamp, `release.sh`, the release run, the Homebrew sha256 check, `--verify-install` and the filled formula. `eat-the-broccoli` is the pattern catalog its sweep applies, carried verbatim from core's vendored copy of EmpiricaAI/broccoli (2.11.0, as of core 1.14.15). `scripts/broccoli.sh` now points at the bundled skill.
- **`forecast` skill**, from core 1.14.15: turns "what comes next" into graded predictions, each with an evidence kind, a capped confidence and a falsifier; asks at most three questions through `request_user_input`, each with a predicted answer; creates planned goals only after the user confirms; and gardens past predictions.

### Changed
- **The constitution skill is now an index, as in core 1.14.15.** The 3,300-word pinned skill, which the skills catalog told the model to read at every session start, becomes an unpinned index of about 550 words that routes each moment to the skill covering it. Its deeper sections move to three new task skills from core: `artifact-graph` (typing, connecting and retracting artifacts, and the cognitive immune system), `practice-model` (which practice work belongs to) and `authoring-guidance` (where guidance belongs and how to write it). ecodex keeps the recovery steps core dropped, because their path runs through `empirica diagnose --frontend ecodex`. The base prompt follows: its routing table sends each moment to these skills, its list of framework skills drops the constitution, and it gains core's per-transaction completion rule and the multi-target proposal that replaced Shared Epistemic Records.
- **Empirica hooks re-vendored from core 1.14.15** (`f401a4735b89`; CI's empirica-core pin moves with it). Seven hooks change: the post-compact and session-end memory swap is fixed and now opt-in (`EMPIRICA_MEMORY_SWAP=1`), a `[wake]` prompt makes `tool-router` inject the pending inbox and a re-arm reminder, the Monitor arm text says to poll the mailbox after every re-arm, and Shared Epistemic Record support is gone. The session-init speedup (core's `get_tty_key` memo) lives in core's library, so it reaches ecodex with the empirica install itself. Core's new `ruling-shape.py` hook is not vendored: it reads Claude Code's question tool, whose payload ecodex's `request_user_input` does not share.
- **`ewm-interview` skill**: Phase 6 provisions a standalone practice with `--no-cortex --substrate local`, and Phase 7 gives each practice in the cockpit profile a `resume:` line (`ecodex resume --last`) so a cockpit refresh resumes the pane's ecodex session. It still drafts the profile itself, because `provision-practice --cockpit-profile` (which takes `--launch` and `--resume` since core 1.14.14) builds only a fixed tmux layout; the skill offers it for that case with both commands passed. A standalone practice no longer needs `--tenant` or `--org`.

### Fixed
- **Changing the working directory and forking into a managed worktree work in sessions that load the empirica plugin.** ecodex widens each session's sandbox with the plugin's writable roots, and it installed the widened permissions without the permission profile's identity. The TUI checks that a new session runs the configured profile before it switches to it, so every directory change and worktree fork was refused with *Requested directory or permissions not applied.* The widened permissions now keep the profile identity and the profile's workspace roots. Two codex-core test files that had not been updated for the 0.164.0 base compile again, so the crate's unit tests run.
- **The plugin bundle rebuilds when a file is added to it.** `include_dir` tracks the bytes of files it already embeds but, on stable Rust, not which files a directory holds, so a new skill or hook script was left out of local builds and tests until something else forced a rebuild. A `build.rs` now registers the three embedded directories and every entry in them with cargo, as upstream's skills crate does. Release builds were not affected, because the version bump rebuilds every crate.

## [0.164.1] - 2026-10-24

### Changed
- **Empirica hooks re-vendored from core 1.14.13** (`c6fe4db80244`). `session-init.py` drops the canonical-loop auto-install path that core retired (the loop pickup hooks were already on ecodex's retired list, so no wiring changes). The `empirica-constitution` skill gains core's two new §III-b sections, *Split before you log* and *Provenance and visibility*, ported into ecodex's curated copy. Core's new Claude-Code-host scripts (Chrome MCP health check, ENP cron watcher, agent generator) are not vendored.
- **Release workflow**: `cargo build --jobs` is capped at 2 on the Linux runners (the 0.164.0 x86_64 job died three attempts running at the 16 GB runner memory ceiling before a fourth passed), and `workflow_dispatch` takes an optional `targets` subset so one target can be rebuilt against an existing tag. The subset filter runs in a `plan` job that emits the matrix: the first cut of this change put it in a job-level `if:` reading `matrix`, which GitHub rejects at parse time, and `release.yml` was unloadable on main for six hours (every push produced a zero-job failed run). CI now lints workflow files with actionlint.
- **Retired pickup hooks removed from the shipped plugin**: `loop-install-pickup.py`, `loop-uninstall-pickup.py`, `listener-install-pickup.py`, `listener-uninstall-pickup.py` were on the vendoring tool's retired list since 2026-06-24 but had been re-added and shipped frozen at core 1.12.15 content. Never wired in `hooks.json`, so no behaviour changes.
- **`scripts/broccoli.sh`** lints owned crates only (`clippy --no-deps`); upstream crates' lint debt under a new toolchain no longer gates ecodex.

### Security
- `ctutils` 0.4.2 → 0.4.5 in `Cargo.lock` (RUSTSEC-2026-0385, transitive via `digest`/`sha2`); scoped cargo audit is clean again.

## [0.164.0] - 2026-10-23

### Changed
- **Upstream base is codex 0.164.0** (`rust-v0.164.0`, 935 upstream commits since
  0.160.0). Notable upstream changes riding in: new `PreModelRequest` and
  `PostModelRequest` hook events beside ecodex's `TaskCompleted` and
  `PostToolUseFailure`; plugin hook approval bound to plugin contents; `zip`
  9.0.0, which clears the last three advisories; sandbox hardening for
  case-variant paths and replaceable symlinks; the network proxy checks
  permission before DNS. Upstream dropped the `namespace_tools` provider
  capability; function-only providers still receive no namespace tools, so the
  translator path behaves as before. The TUI no longer carries a personality
  override.

### Fixed
- **Hook output on the `run-hook` events reaches codex.** The output translator
  used to reduce every event it had no typed arm for to a bare
  `{continue: true}`, so on PreCompact, PostCompact, SubagentStart,
  SubagentStop and the rest a script's `systemMessage` or `continue: false`
  never arrived. It now passes the universal fields every codex output schema
  accepts, carries SubagentStart context and SubagentStop block decisions, and
  sends Interrupt only the `systemMessage` its schema takes.

## [0.160.5] - 2026-10-20

### Changed
- **Vendored empirica hooks follow core 1.14.12.** The Sentinel no longer lets a
  heredoc, a comment or a double angle bracket hide text from the gate, treats
  execution-changing variables as non-inert, and knows macOS and docker read
  verbs in every work type and inside pipes, chains and substitutions;
  credentials never reach stored artifact text; a tool result that reports
  `ok: true` is not recorded as a dead end; and the statusline reads its
  budget figure from the right field.
- **Docs aligned with the code.** Eleven docs under `docs/ecodex/` corrected
  against HEAD: hook payload fields and event counts, the skill namespace, the
  discovery filter's full rule set, the legacy Hugging Face profile error, and
  what the output translator does for the events that only `run-hook` serves.
- **Two committed insta scratch files removed** and `*.pending-snap` ignored.

### Security
- **`rustls` 0.23.46 and `quinn-proto` 0.11.19.** Clears nine advisories reachable
  from the translator's HTTP stack. The three remaining `zip` advisories need the
  9.x line, a breaking upgrade upstream owns.

## [0.160.4] - 2026-10-19

### Changed
- **Vendored empirica hooks follow core 1.14.11.** Compaction restores its own
  session's snapshot rather than the newest in the project; a start in one
  practice no longer binds to another practice's open transaction; SessionStart
  adopts only a transaction nobody alive owns; pre-compact no longer stashes the
  working tree and never vetoes compaction; the EWM loader reads the single-user
  protocol that `/ewm-interview` writes; and the Sentinel guards gained the
  variation families an independent review found. Two new lib modules the hooks
  import, `instance_clash` and `deploy_gap_cache`, are vendored with them.
- **Firewall drift-guard reads call arguments as data.** A `False` passed to a
  call inside an `if` test no longer counts as a disabled branch; `if False and
  (...)` is still caught.

## [0.160.3] - 2026-10-15

### Fixed
- **A too-old Python now says so.** The hooks need Python 3.10 or newer, but
  when `empirica` was not on PATH the launcher fell back to the system
  `python3`, which on macOS is 3.9. The gate then crashed on an import and the
  denial showed a raw traceback. A crashing hook now has its interpreter's
  version checked, and a too-old one is named with what to install.

### Changed
- **Vendored empirica hooks follow core 1.14.9.** The sentinel gate now denies a
  CHECK whose timestamp it cannot read when expiry or compact checks are on, and
  honours timezone offsets in it. No other hook changed.
- **Security updates.** `openssl` (seven advisories, five high), `cmov` and
  `serde_with` are bumped within their compatible ranges, and the npm tooling
  lockfile pins the fixed `undici`, `hono`, `qs`, `fast-uri`, `browserslist`,
  `ip-address`, `js-yaml` and `proxy-addr`. Advisories that need a breaking
  upgrade (`gix`, `hickory`, `jsonwebtoken`, `opentelemetry_sdk`,
  `aws-smithy-json`) are still open.
- **TUI unit tests render a fixed version.** Snapshots no longer go stale on a
  patch release.

## [0.160.2] - 2026-10-06

### Fixed
- **A replayed tool call keeps its namespace.** The tool-name sanitizer
  (0.157.7) also rewrote the `namespace` of calls in history, so a namespace
  like `test_namespace::` came back as `test_namespace__`. Only the `name` the
  Responses API validates is rewritten now.
- **`ecodex exec -m <gpt model> -c model_provider=…` honours the provider you
  named.** The headless auto-routing of OpenAI-family models to the built-in
  `openai` provider overrode an explicit `-c model_provider`; it now steps aside.
- **The TUI honours `-c model_provider=…` too.** A config-file GPT model paired
  with another provider is still routed to `openai` at start, but a provider
  named on the command line is left alone.

## [0.160.1] - 2026-10-05

### Changed
- **Hooks re-vendored from empirica 1.14.8.** Two hooks change. The Sentinel
  no longer refuses a PREFLIGHT whose claims are keyed `statement` or `text`
  (core treats both as `claim` now) and a claim it cannot store is reported
  instead of dropped; its SQL scan reads comments, every statement and `-cmd`,
  and its refusal names only the real cause. `session-init` no longer prints
  *Failed to persist budget state … run empirica project-init* inside an
  initialised practice: when it cannot resolve the practice root it skips the
  write and says so (*practice root unknown for this SessionStart (source=…,
  cwd=…)*), and the resolver's own error now lists what it tried.

### Added
- **The statusline shows context use and the active model under ecodex.**
  The TUI now hands the plugin statusline what it knows and the script cannot
  find on its own — the percentage of the context window in use and the model
  slug — on stdin, in the shape Claude Code's statusline payload uses
  (`context_window.used_percentage`, `model.{id,display_name}`). The compact
  line gains its context segment and names the model; the script's
  `~/.empirica/context_usage_<thread id>.json` side file now exists for ecodex
  sessions too.

### Fixed
- **The base prompt gives the exact shape of a PREFLIGHT claim.** Core
  records a claim only when its text is under the key `claim`; an item keyed
  `statement` (the falsifier shape) is dropped without a word, the PREFLIGHT
  looks fine, and the Sentinel then refuses the first praxic call with *No
  CHECK, and no grounded claims declared at PREFLIGHT*. The prompt now shows
  the item (`{"claim", "grounding", "scope", "count"}` / `"ref"`) and tells
  the model to compare the response's `claims.declared` echo with what it
  sent. Core has the matching report (alias and a visible drop count).

## [0.160.0] - 2026-10-04

### Changed
- **Upstream base moved to codex 0.160** (`rust-v0.160.0`, 334 commits since
  `rust-v0.157.0`). What users get from upstream 0.158–0.160, in short: a
  compact welcome screen; opt-in `instant_interrupt` to steer the model
  mid-response; copy-on-select and right-click paste in fullscreen mode, with
  transcript selections keeping their Markdown; sessions outside a project
  when policy permits; `codex mcp add --oauth-client-secret` for MCP servers
  that need a pre-registered OAuth client; terminal-input approval on by
  default for elevated commands; `.aws` protected by default under writable
  roots; explicit provider model catalogs no longer pick up unsupported bundled
  models; faster plugin loading; SQLite startup stalls and the duplicated
  resend of queued messages after a reconnect fixed; many Windows and macOS
  sandbox fixes. Removed upstream: automatic follow-up prompt suggestions
  (`tui.prompt_suggestions`) and the bundled `plugin-creator` skill.
- **Hooks re-vendored from empirica's development branch at `d270daac7`**
  (after 1.14.6; the next core release carries the same commits). Five
  files change: the context-budget state is written to the `sessions.db`
  the hook already resolved, so the recurring *Failed to persist budget
  state: Cannot determine sessions.db path* is gone; `post-compact` ignores
  a `SessionStart` whose `source` is not `compact`, so a new or resumed
  session no longer opens a second empirica session; `session-init` reads
  the bootstrap context where `project-bootstrap` now puts it and says
  *Project loaded; nothing retrieved* instead of *No context loaded* on an
  empty practice; the Sentinel no longer gates `readlink`, `realpath`,
  `git merge-base` or `claude --version`, scans SQL with quoted literals
  blanked (a `LIKE '%update%'` is a read), treats pure-read Cortex/CRM MCP
  tools as noetic in every phase, and names a command substitution as the
  reason when that is what it refused. (The matching CLI-side fixes —
  `goals-activate` linking only an open transaction, the
  `delete-artifacts` phantom-CHECK purge — come with the empirica release,
  not with ecodex.) Not vendored: core's new `ruling-shape.py`, which
  targets a Claude Code tool codex does not have.
- **The `/model` picker's three broken rows are fixed, and Claude is wired.**
  `kimi-for-coding` (not a Moonshot model id) is now `kimi-k3` (1M context);
  `deepseek-reasoner` (retired by DeepSeek) is now `deepseek-v4-pro` (1M);
  `claude-sonnet-4-6` pointed at a provider nothing defined and is now
  `claude-sonnet-5-5` backed by a new `[model_providers.anthropic]` block and
  a `claude-*` route in `translator-upstreams.toml` (Anthropic Messages API
  through the translator; key `ANTHROPIC_API_KEY` or `anthropic.api_key`,
  skipped with a warning like any keyless route). The six picker rows that
  carried no context window now do, with the evidence recorded in the seed.
  Existing installs keep their own `translator-upstreams.toml`; copy the
  `anthropic` block from the shipped file to use the Claude row.
- **ecodex on the new base.** The brand title (`∴ ecodex (vX) · turtles all
  the way down`) now comes from one place upstream introduced for the session
  header and the status card. Upstream moved its tooltips into a text asset, so
  ecodex's rebranded "Build faster with ecodex" tooltip is gone; the remaining
  tips are upstream's. The hot-swapped model client passes the session's
  request contributors, as upstream now requires. Dependency pins follow
  upstream again (`gix`, `jsonwebtoken`, `tar` had been bumped by dependabot
  on the old base); the bumps will come back one at a time.

## [0.157.8] - 2026-10-03

### Fixed
- **The `ecodex` binary compiles again.** The single-curated-list change added
  a field to `CuratedEntry` that `ecodex models refresh` did not set, so the
  first v0.157.8 tag built no binaries; the tag was moved onto the fix. CI now
  checks that the shipped binary compiles before anything is tagged.

### Changed
- **The statusline has a compact default.** The bundled
  `statusline_empirica.py` is taken from empirica's development branch just
  after 1.14.6: one line with practice, stage and confidence, open counts, a
  learning delta mark, context and investigate-or-act, with the model at the
  end. The previous layout is one switch away:
  `echo expanded > ~/.empirica/statusline_mode` (or `EMPIRICA_STATUS_MODE`).
- **Hooks re-vendored from empirica 1.14.6.** Four hooks change
  (`sentinel-gate`, `session-init`, `post-compact`, `tool-router`):
  outside a git repository or empirica project the Sentinel now says so and
  allows, instead of failing open through its crash handler; `empirica auth
  status` and the monitor tool's `list` action are reads, not gated; the
  "Sentinel is OFF" repair hint and the tool-router's hints now name ecodex's
  CLI verbs instead of Claude Code's setup and MCP tools; the deploy-gap check
  is skipped under ecodex; and an auto-checkpoint after a CHECK no longer
  writes a second, all-0.5 CHECK row. CI tests the hooks against that release.
- **One list for the curated models.** The `/model` picker's curated entries
  are now read from `models.curated.json`, the seed that also holds their
  metadata, instead of a second list kept by hand in the TUI. A picked model
  can no longer be missing its metadata. Six picker entries that were never
  seeded (Kimi, Claude Sonnet 4.6, DeepSeek R1, and the three local Ollama
  models) are seeded without a verified context window; they keep the figure
  they had and no longer trigger the fallback warning.
- **A failed hook says which event it ran for.** "Hook failed", "Blocked by
  hook" and "Hook stopped" now carry the lifecycle event, as in
  `Hook failed · SessionStart`, so a failure can be traced to the hook that
  produced it.

### Fixed
- **A GPT model in `config.toml` no longer starts on the Mistral translator.**
  When the default model was switched by the model-migration prompt, the
  provider stayed as it was, and the next session sent a `gpt-*` model to
  whatever provider the config named ("no upstream matches model"). ecodex now
  routes a bare OpenAI-family model to the `openai` provider at start, as
  `ecodex exec -m` and the `/model` picker already did, unless a provider was
  chosen explicitly; and the migration prompt saves the provider with the model.
- **The statusline names the right session when several run in one
  directory.** The empirica plugin's statusline resolved its session from the
  tmux pane or, failing that, from the working directory, which is ambiguous
  with two sessions in the same project. The TUI now hands it the codex thread
  id, the key the empirica session-init hook files each session under, both on
  the statusline command's environment (`EMPIRICA_INSTANCE_ID`) and first in its
  resolution order.

## [0.157.7] - 2026-10-03

### Changed
- **Empirica's MCP server is off by default.** It only wraps the `empirica`
  CLI, which ecodex runs directly wherever it has a shell. New configs, and
  configs that gain the plugin entry, now carry
  `[plugins."empirica@empiricaAI".mcp_servers.empirica] enabled = false`. Set
  it to `true` for a client without a shell, such as a GUI or web front end. An
  existing plugin entry is left as it is: add those two lines to turn the
  server off there. The Cortex MCP server is unaffected.

### Fixed
- **Switching an old Mistral session to an OpenAI model no longer fails.** A
  chat model can call a tool by a name OpenAI does not accept: Devstral once
  echoed codex's own "unsupported call: empirica" back as a tool name. That
  name stayed in the session's history, and after `/model` switched to an
  OpenAI model every request failed with a 400 (`input[N].name ... does not
  match pattern`). Requests now replace the characters OpenAI rejects in such
  names with `_`, so existing sessions work again, and the translator does the
  same before a new tool call reaches the history.

## [0.157.6] - 2026-10-03

### Security
- **Two Sentinel bypasses closed.** The empirica hooks are re-vendored from
  empirica 1.14.5. In the earlier copy, a trailing `# --help` or a heredoc line
  let an `empirica-workspace` write through the firewall as a read, and
  `env rm -rf …` passed as a safe prefix.
- **There is no system-wide plugin lock, and the source installer no longer
  claims one.** `ecodex/scripts/install.sh --system` used to write
  `/etc/codex/requirements.toml` and say that it kept the empirica plugin from
  being switched off. codex does not enforce that setting, so the plugin could
  always be disabled. The installer no longer writes the file, and
  `uninstall.sh --system` removes the copy an older install left (only that
  copy, recognised by its first line).

### Changed
- The calibration summary that session start and post-compaction show the model
  now loads under ecodex too (the hooks' new `calibration_block` helper is
  bundled).

### Fixed
- **No plan-tool guidance when the plan tool is off.** With `update_plan`
  disabled, codex removes the plan section from the instructions, but only a
  section with a level-2 heading. ecodex's prompt had it at level 3, so the model
  was still told how to use a tool it did not have. The heading is now level 2
  and the section is removed when the tool is off.

### Documentation
- **Unattended runs.** [`docs/ecodex/INSTALL.md`](docs/ecodex/INSTALL.md#unattended-runs)
  now says what happens in a job nobody watches: in a git repository the Sentinel
  refuses every command that writes, because no one opens a transaction. Run such
  jobs with the plugin off, with `-c plugins.empirica@empiricaAI.enabled=false`
  for one run or `enabled = false` in a runner's own `CODEX_HOME`.

## [0.157.5] - 2026-10-02

### Changed
- **DeepSeek, Qwen, GLM and Kimi go through the translator.** The default config
  pointed them straight at their Chat Completions APIs, which codex cannot speak.
  New installs now point them at `codex-empirica-translator`, and the routes file
  ecodex writes includes their routes; add a key (`deepseek`, `dashscope`,
  `zhipu` or `moonshot` in `~/.empirica/credentials.yaml`, or the environment
  variable) and start the translator. An existing `config.toml` or
  `translator-upstreams.toml` is left as it is. OpenRouter stays direct: it serves
  the Responses API itself.
- **The translator starts with the routes it has keys for.** A route whose key is
  missing used to stop the translator from starting at all; it is now skipped with
  a warning, and the translator refuses to start only when no route has a key.
- **The source installer matches the prebuilt one.** `ecodex/scripts/install.sh`
  now builds and installs `codex-empirica-translator` and sets up the empirica CLI
  when it is missing.

### Fixed
- **Interactive ecodex starts again.** Since 0.157.2, `ecodex` (the TUI) could
  fail at start with "this CLI has no complete local package; install a packaged
  Codex CLI or use the standalone installer". Upstream codex now starts a
  background app-server by default, and sets it up from a packaged CLI layout that
  ecodex does not ship. ecodex now leaves that off by default; `ecodex exec` was
  never affected. On an older build, add `daemon_auto_start = false` under
  `[features]` in `~/.codex/config.toml`, or pass `--no-daemon`.
- The default config's strict-mode note said prebuilt installs do not run strict
  mode. They do: the `ecodex` binary turns it on at startup on every install path.

## [0.157.4] - 2026-10-02

### Fixed
- **The Sentinel runs on pipx, uv and Homebrew installs of empirica.** ecodex ran
  the empirica hooks with the first `python3` on PATH. Those installers keep
  empirica in a private environment, so on a machine whose `python3` is the
  system one the hooks could not import empirica, and every tool call was let
  through ("Empirica Sentinel is OFF"). The install script sets empirica up with
  pipx since 0.157.3, so fresh installs were affected. Hooks now run with the
  interpreter of the `empirica` command on PATH, and fall back to `python3` only
  when there is none.

### Added
- **The model is told when the shell output it read was partial.** When a
  command's own `| head -N` or `sed -n` range returned exactly that many lines, or
  the response declared itself one page of more (`has_more`, `truncated`, a
  `matched` count above what was returned), the model gets a one-line notice, so
  a partial view is not read as the whole answer. Shell calls only; it never
  blocks or changes the output.

### Changed
- **The default config says what is true.** The `config.toml` ecodex writes on
  first start no longer tells you to run the `ecodex-translator` script, which
  prebuilt installs never had: start `codex-empirica-translator` instead (no
  flags). It also stops implying a DeepSeek default model — those lines sat in
  the wrong table and never took effect; ecodex starts on codex's own default
  until you pick one. The `scripts/ecodex-translator.sh` wrapper is removed; the
  translator binary does everything it did.

## [0.157.3] - 2026-10-02

### Fixed
- **Mistral shell calls no longer fail.** Devstral fills the shell tool's optional
  `justification` without `sandbox_permissions`, and codex rejects that combination,
  so every shell call was refused. The translator now drops a `justification` that
  comes without `sandbox_permissions`; on its own it requests nothing. Calls that do
  ask for escalation pass through unchanged.
- **Rate limits are waited out instead of hammered.** After a provider's 429, codex
  retried within a fraction of a second and gave up within about a second. The
  translator now retries a 429 itself: it waits for `Retry-After` when given,
  otherwise backs off exponentially from 2 seconds, capped at 30 seconds per wait.
  It also serves each request on its own thread, so one waiting or streaming session
  no longer blocks the others.

### Changed
- **The installers set up the empirica CLI.** The install script (and `ecodex
  update` on that channel) installs the empirica CLI with `pipx` or `uv` when it is
  missing, and stays quiet when it is present; it used to print a reminder every
  time. The Homebrew formula now depends on the tap's `empirica` formula.

## [0.157.2] - 2026-10-01

### Added
- **The onboarding interview now opens one ecodex per practice.** The bundled
  `ewm-interview` skill used to stop after provisioning practices. Its new Phase 7
  drafts an empirica cockpit profile with one ecodex pane per practice, in the
  directory each practice was created in. It shows the draft and asks before writing
  it, never overwrites an existing profile, and checks that the cockpit can read the
  profile. It then gives `empirica cockpit launch --profile <name>` to run.
  Phase 6 now also asks where new practices should live, offering the folder beside
  the current practice when that is where the others are.

### Fixed
- **Every install channel now gets the empirica plugin.** The install script,
  Homebrew, the release tarball and `cargo install` used to put binaries on disk and
  nothing else. Only the source build installed the plugin and the config, so most
  installs ran ecodex as plain codex: no Sentinel, no hooks, no skills. The plugin is
  now built into ecodex. The first session (`ecodex`, `exec`, `resume`, `fork`):
  - writes the plugin to `~/.codex/plugins/cache/empiricaAI/empirica/`;
  - creates a curated `~/.codex/config.toml` when there is none;
  - enables the plugin in an existing config that lacks it, while an explicit
    `enabled = false` is respected.

  Each upgrade refreshes the plugin. A `cargo install` that lacks the
  `codex-empirica-plugin` binary gets a warning saying how to add it.
- **Mistral works from a prebuilt install.** `codex-empirica-translator` now runs with
  no flags: it reads `~/.codex/translator-upstreams.toml`, which ecodex writes with
  the Devstral, Codestral and Mistral routes, and takes the key from
  `~/.empirica/credentials.yaml` (`mistral.api_key`) when `MISTRAL_API_KEY` is unset.
  The setup used to depend on an `ecodex-translator` script that only existed in a
  source checkout.

### Changed
- **The plugin is now `empirica@empiricaAI`** (was `empirica@nubaeon`). Existing
  configs are migrated on the first session with their settings intact. The old cache
  directory is left in place for sessions still running from it, and can be deleted
  once they have exited.
- **The default config no longer carries a private LAN provider.** The three local
  models in the `/model` picker now use codex's built-in Ollama provider
  (`localhost:11434`).
- **The install, update and Mistral docs are rewritten** for the new behaviour.

## [0.157.1] - 2026-09-28

### Fixed
- **`ecodex update` now works for ecodex's own install channels.** Before, it only
  recognised Homebrew on macOS and openai/codex's `~/.codex/packages` layout, so the
  install script, Homebrew on Linux and `cargo install` all failed with "Could not
  detect the Codex installation method" and a link to OpenAI's docs. It now detects
  them from where the binary lives:
  - A Homebrew `Cellar` path, on macOS or Linux, runs `brew upgrade EmpiricaAI/tap/ecodex`.
  - `$CARGO_HOME/bin` re-runs `cargo install --git https://github.com/EmpiricaAI/ecodex codex-cli`.
  - The install-script layout re-runs `install.sh` into the same directory, so a custom
    `--prefix` install is replaced in place.

  A layout it cannot identify, such as a source build, gets the update command for
  each channel instead of OpenAI's URL.
- **The update-available check now works for Homebrew installs.** It used to query a
  formulae.brew.sh cask that doesn't exist for the EmpiricaAI tap; every channel now
  reads ecodex's GitHub releases.

## [0.157.0] - 2026-09-25

### Changed
- **Upstream sync to rust-v0.157.0** (865 commits from openai/codex across three
  releases; 43 conflicts resolved by code read). ecodex features carried through the
  merge: mid-session provider swap, silent hook-context recording, cross-provider
  model-selection persistence, plugin statuslines, curated models, the `writable_git`
  sandbox opt-in (the auto-merge had dropped it from upstream's new settings struct),
  ecodex update commands and release URLs. Upstream's new logo renderer now draws the
  Empirica "E" mark on the welcome screen and fresh conversations.
- **Re-vendored empirica hooks to 1.14.3** — the silent-failure fix class
  (transaction-open predicate, hook counters read from and kept beside the right
  transaction, claim lookups that fail no longer deny, the Sentinel says when it cannot
  run instead of silently allowing), `ran` claims that certify only with scope and
  count, CHECK thresholds keyed on the practitioner, and a pre-compact snapshot of the
  transaction the Sentinel would actually find.
- **The model-facing empirica prompts were rewritten for empirica 1.14**: the base
  instructions and the `AGENTS.md` reminder now teach the claims contract, falsifiers,
  the artifact types and retraction, and use ecodex's own tool names.
- **All eight bundled empirica skills rewritten from 1.14.1 for ecodex** — including
  the three framework skills — with ecodex's tools (`spawn_agent`,
  `request_user_input`, `apply_patch`) in place of Claude Code's.
- **Docs**: README, `cross-ai-mesh.md` (now built around the native mesh listener),
  `monitor.md` and `model-notes.md` (GPT-6, a Claude row, caching as the second deciding
  question) rewritten.

### Fixed
- The `monitor` tool is no longer offered in environment-less requests (such as
  recap generation), which must carry no tools.
- A server-wide MCP session approval is now scoped to the plugin that provides the
  server, matching upstream's plugin-scoped approvals.
- `setup-codex.py` stamps the vendored empirica commit, not the annotated tag object.
- UI tests that waited for the upstream "OpenAI Codex" header now look for the ecodex
  header.

## [0.154.0] - 2026-09-17

### Changed
- **Upstream sync to rust-v0.154.0** (249 commits from openai/codex, one hop
  from 0.153.4; 21 conflicts + 3 auto-merge integration fixes resolved by code
  read). Upstream highlights ecodex users see: fork-aware token-budget startup
  and per-model experimental-context gating, a reworked Guardian V2 async
  scorer, richer model-selection collaboration modes, and Vim redo in the TUI
  composer. ecodex features preserved through the merge: the EMPIRICA_INSTANCE_ID
  sandbox-shell injection, cross-provider model-selection persistence, curated
  model presets, and the worktree-aware sandbox protection.
- **Re-vendored empirica hooks to 1.13.47** — sentinel-gate firewall hardening
  (multi-statement chains now require every segment safe; a closed-transaction
  recovery path), mailbox-poll truncation-blindness fix, and OAuth-or-api_key
  credential resolution in the session hooks.

### Added
- `scripts/broccoli.sh` — the deterministic half of the eat-the-broccoli quality
  sweep wired for ecodex's Rust stack, fork-scoped to owned crates.

## [0.153.4] - 2026-09-06

### Dependencies
- Post-0.152.0 Dependabot triage (cargo subset only — npm alerts are
  upstream's JS tooling lockfile, per standing scope): actix-http
  3.11.2 -> 3.13.1 and cmov 0.5.3 -> 0.5.4 fixed within compatible
  ranges (neither reachable from the shipped binaries; fixed as
  hygiene). Two advisories are REAL but blocked on upstream and remain
  open: hickory-proto NSEC3 unbounded-loop (high, reachable via the
  rama DNS stack — rama's alpha pins hickory 0.25 with no fixed
  release) and opentelemetry_sdk W3C-baggage unbounded allocation
  (medium — the fixed 0.32 line requires the reqwest 0.13 migration
  the upstream workspace hasn't made). Both re-checked at next sync.

## [0.152.0] - 2026-09-01

### Changed
- **Upstream sync to rust-v0.152.0** (456 commits from openai/codex, one
  hop from 0.149.0; 29 conflicted files resolved by code read). Upstream
  highlights ecodex users see: new `Interrupt` hook event, restructured
  per-step settings (`StepSettings`), code-mode startup prewarm, richer
  mailbox turn-start options.
- **Hook surface now 14 events**: upstream's new `Interrupt` joins
  ecodex's `TaskCompleted` / `PostToolUseFailure` across the engine,
  schemas, TUI hooks browser, and analytics labels.
- **`ecodex --version` identifies as `ecodex`** (was `codex-cli`, the
  crate name); homebrew formula test and installer fakes updated in
  lockstep.

### Fixed
- **Provider tool-filter re-woven** into upstream's rebuilt
  responses-lite request block — upstream's version shipped unfiltered,
  which would have re-broken local llama.cpp/vLLM providers that hard-400
  on OpenAI built-in tool types.
- Preserved ecodex behaviors re-woven onto restructured upstream paths:
  T78 provider hot-swap (single commit path via `update_settings_if`;
  the turn-context duplicate swap removed), mesh wake on the new
  mailbox `TurnStartOptions` API, silent recording of hook-injected
  additionalContext, SessionEnd-clamp warning suppression for the
  bundled plugin, `monitor` tool on the new `ToolOutput` trait.
- Removed the dormant `Op::UserInputWithTurnContext` protocol variant
  (zero consumers; its own comment marked it pending cleanup).
- `Cargo.lock` regenerated with security floors re-pinned (third sync
  running the wholesale-lock regression appeared): quinn-proto 0.11.16,
  openssl 0.10.81, serde_with 3.21.0; gix kept at 0.83.
- Vendored `session-monitor-arm.py` re-synced from empirica@develop.

## [0.149.0] - 2026-08-25

### Changed
- **Upstream sync to rust-v0.149.0** (622 commits from openai/codex,
  one hop from 0.147.0; 37 conflicted files resolved by code read).
  Notable upstream changes ecodex users see: native mid-turn steering
  (`Op::TurnInput` / `RecoverTurn`), consolidated hooks engine, the
  `psp` flag migrated into the features system.
- **Steering machinery deduplicated.** Upstream 0.149 ships turn
  steering natively; ecodex's earlier steering-admission chain
  (`user_input_or_turn`, `UserMessageAdmission`, `SteerInputError`)
  was fully superseded and removed. The ecodex mesh-wake spine
  (Monitor / ntfy doorbell `inject_response_items`) is preserved,
  remapped onto upstream's new mailbox API.
- **Pinned-skill BODY auto-injection removed** (David-ratified). The
  `pinned: true` frontmatter flag survives as FRAMEWORK-skill metadata
  and the skills catalog prompt now instructs the model to proactively
  Read framework SKILL.md files (and re-Read after `/compact`);
  guaranteed-ambient framework content routes through the plugin's
  AGENTS.md channel instead of per-session injection. Rationale:
  measured pinned bodies at 40.5% of the empirica frame — the main
  driver of small-context-model failures.
- **Vendored empirica hooks re-synced** (sentinel-gate, tool-router):
  the Sentinel recovery escape now uses the stricter whole-command
  predicate (`is_safe_empirica_statement`), closing a chained-statement
  bypass where a safe leading verb could smuggle a second mutating
  statement past the gate.

### Fixed
- Preserved ecodex behaviors re-woven onto restructured upstream code
  paths: T78 provider hot-swap (`model_provider` thread-settings
  override + ArcSwap ModelClient), silent recording of hook-injected
  additionalContext (model reads it, screen stays clean — upstream's
  new envelope path would have rendered it), TUI plugin statusline
  sources, and MCP server-scope approvals (ported onto upstream's
  `ReviewDecision` rename).
- `Cargo.lock` regenerated with security floors re-pinned:
  quinn-proto 0.11.16, openssl 0.10.81, serde_with 3.21.0.

## [0.147.2] - 2026-08-18

### Added
- **Pre-sandbox practice bootstrap.** A fresh workspace (no `.git`, no
  `.empirica`) now becomes a working empirica practice at session start:
  the plugin's SessionStart hook (harness-side, before any sandboxed
  command) runs `git init` + `empirica project-init` — idempotent,
  fail-open, with refusal guards (payload-vs-process cwd mismatch,
  nested-under-ancestor-repo, `$HOME`, filesystem root) and
  `EMPIRICA_AI_ID` persisted into the fresh `project.yaml`.
- **CLI-parity CI guard.** A vendored-hooks test source-discovers every
  `empirica` subprocess argv in the vendored Python hooks and Rust core
  and checks each subcommand + flag against the real installed empirica
  CLI parser, catching wrapper/CLI drift before it becomes a silent
  capability loss.

### Changed
- **Re-vendored the empirica hook layer to develop @1.13.25-era.**
  Sentinel firewall over-gating fixes (arithmetic expansion no longer
  misparsed as command substitution; quote-aware heredoc detection;
  progressive chain splitting; `noetic-batch` always-open — no praxic
  gating weakened, verified by invariant guard + behavioral controls);
  post-compact relevance now driven by the latest PREFLIGHT
  `task_context`; optional statusline model tag. Vendored onboarding
  prose corrected for ecodex's self-provisioning model (empirica's
  `setup-claude-code` deliberately refuses ecodex).
- **Chat-translator providers no longer receive uncallable namespace
  tools**: `namespace_tools` capability now derives from
  `supports_openai_builtin_tools`, so function-only providers get
  namespace specs dropped instead of shipped broken.

### Fixed
- **`writable_git` now works in linked git worktrees.** With
  `[sandbox_workspace_write] writable_git = true`, the write grant only
  covered `<project_root>/.git` — in a linked worktree that is a one-line
  gitdir pointer file, so every `git add`/`commit` failed against the real
  git state under `<main-repo>/.git` (read-only filesystem on `index.lock`).
  Write entries targeting a `.git` pointer file now expand to the resolved
  per-worktree gitdir and the common git dir, with the escalation-sensitive
  shared entries (`HEAD`, `config`, `hooks`, `info`, `modules`, sibling
  `worktrees`) pinned read-only — a sandboxed worktree session can commit,
  but cannot plant hooks/config that would execute unsandboxed in the main
  checkout, nor touch sibling worktrees' state. Submodule gitdir pointers
  get their self-contained gitdir. Verified end-to-end under the real
  bubblewrap sandbox. `writable_git = false` behavior is unchanged.

## [0.147.1] - 2026-08-13

### Fixed
- **Critical: `codex-code-mode-host` binary now shipped.** The `0.147.0`
  upstream sync made `code_mode_host` a `Stage::Stable`,
  `default_enabled: true` feature — and any model whose `models.json`
  entry declares `tool_mode: code_mode_only` (currently `gpt-5.6-sol`,
  `gpt-5.6-terra`, `gpt-5.6-luna`) has no fallback path: `effective_tool_mode`
  only degrades `CodeMode` to `Direct` on a missing host, not
  `CodeModeOnly`. `gpt-5.6-sol` is this repo's own default configured
  model, so this broke real usage, not just an edge case. `codex-cli`
  itself never needed the `v8`-backed `codex-code-mode-runtime` crate (only
  `codex-code-mode-host` does), but that binary was never added to
  `.github/workflows/release.yml`, `scripts/install.sh`, or the Homebrew
  formula — v0.147.0's published release therefore shipped without it,
  and any code-mode-only model failed every tool call with `failed to
  spawn code-mode host ... No such file or directory`. We don't build
  `codex-code-mode-host` ourselves: its `v8_enable_sandbox` feature has no
  prebuilt archive published by `rusty_v8` for any platform in at least
  its last 15 releases, so building it means compiling V8 from source
  (hours, `depot_tools`/`gn`/`ninja`). `codex-code-mode-host` is
  unmodified upstream code (verified zero ecodex commits touch
  `code-mode-host`/`-runtime`/`-protocol` since the `0.147.0` merge), and
  upstream's own `rust-v0.147.0` GitHub release already publishes the
  exact binary we need — `.github/workflows/release.yml` now fetches it
  from there per-target (`codex-rs/UPSTREAM_SYNC_TAG` records which
  upstream tag to pull from; bump it alongside future upstream syncs) and
  packages it as a fourth binary alongside
  `ecodex`/`codex-empirica-plugin`/`codex-empirica-translator`, installed
  by `scripts/install.sh` + the Homebrew formula. Verified fix end-to-end:
  `gpt-5.6-sol` exec succeeds with the fetched binary in place.

### Dependencies
- Post-0.147.0 Dependabot triage (49 alerts, Rust-ecosystem subset only —
  npm/pnpm alerts are upstream's own JS tooling lockfile, not reviewed
  here): 4 real, shipped-in-`codex-cli` advisories fixed by `cargo update`
  within existing compatible ranges — `quinn-proto` 0.11.14 → 0.11.16
  (RUSTSEC-2026-0185, re-introduced by taking upstream's Cargo.lock
  wholesale during the 0.147.0 merge; was already fixed pre-sync),
  `webbrowser` 1.0.6 → 1.2.2 (RUSTSEC-2026-0257, argument injection —
  reachable via `codex-login`'s OAuth browser-open flow), `openssl`
  0.10.75 → 0.10.81 (8 GHSA advisories across AES key-wrap, buffer
  bounds, and callback-length checks), `serde_with` 3.17.0 → 3.21.0
  (KeyValueMap panic on empty sequence/map). Post-fix `cargo audit`:
  0 vulnerabilities, 6 pre-existing `unsound`/`yanked` warnings (no CVE).
  Two advisories remain genuinely blocked, both already tracked as their
  own goals: `hickory-proto` (capped by `rama-dns`'s own `^0.25` pin, a
  transitive dep we don't control) and `opentelemetry_sdk` (workspace
  0.31→0.32 bump blocked on `tracing-opentelemetry` not yet targeting
  `opentelemetry` 0.32 in any release).

## [0.147.0] - 2026-08-12

### Changed
- **Upstream base sync `0.146` → `0.147`.** Merged upstream `rust-v0.147.0`
  (1530 files touched). Notable composite areas: skill-catalog rendering
  moved from `core-skills` into a new `ext/skills` extension crate (ported
  ecodex's `pinned: true` framework-skill lifecycle text + frontmatter
  parsing to the new location); provider representation changed from a
  plain `ModelProviderInfo` struct to a `SharedModelProvider` trait object
  (adapted the T78 provider hot-swap feature accordingly); a
  `defer_loading`/`namespace_tools`-aware responses-lite tool encoding path
  was added upstream (composed with ecodex's `filter_tools_for_provider`).

### Fixed
- **`install.sh` broken pipe under `set -o pipefail`.** Version-resolution
  (`curl ... | grep -m1 ... | sed ...`) broke the documented one-liner
  installer for every fresh user, not just version-drift recovery — `grep -m1`
  closes its end of the pipe as soon as it matches, while curl is often still
  writing, and curl's resulting "Failure writing output" exit propagated
  through `pipefail`/`set -e` to kill the script. Fixed by capturing curl's
  output into a variable first.

### Added
- **`scripts/release.sh --verify-install`** — an opt-in release-gate step
  that runs `install.sh` against a scratch prefix pointed at the just-cut
  release and checks the installed binary reports the right version. Catches
  the bug above (and future ones) before it reaches a user's machine.

## [0.146.0] - 2026-08-02

Upstream base sync `0.145` → `0.146` (127 upstream commits). Upstream codex is
alpha-only above `0.137`, so ecodex ships a clean `0.146.0` on the pinned
`0.146.0-alpha.10.1` base.

### Added
- **Root [`ARCHITECTURE.md`](ARCHITECTURE.md)** — a top-level architecture map
  (fork boundary, the three moving parts, the harness/enforcement layer, the
  de-Claude pipeline, known tensions), in the shape of Empirica's.

### Changed
- **First-launch welcome is now a static Empirica mark** by default instead of an
  animation; the koru-spiral (and upstream variants) remain available on `Ctrl+.`.
- **Re-vendored the Empirica plugin to 1.13.0.** Notable: `sentinel-gate` gains a
  read-only-by-naming-convention rule that stops the firewall over-gating read
  verbs (41/279 CLI verbs were being denied pre-CHECK), plus additional
  credential redaction (Authorization headers, `token <hex>`, `user:token@host`
  git URLs).

### Fixed
- **Dead-end noise.** The `tool-failure` hook now filters operational noise
  (timeouts, SIGTERM/SIGKILL, connection-refused, DNS) and success-markers before
  recording a dead-end, and redacts credentials — previously any tool failure
  ≥20 chars became a permanent "avoid re-trying" dead-end. Fix re-vendored from
  Empirica (the vendored copy needed the re-vendor; a package upgrade doesn't
  reach it).
- **Amazon Bedrock config.** `supports_openai_builtin_tools` had a serde default
  of `true` but a derived `Default` of `false`, so a bedrock provider from a
  config that omitted it failed the "only `base_url`/`auth`/`http_headers`/`aws`
  may change" validation. Normalized before the check.
- **`exec` provider routing.** OpenAI-family models (`gpt-*`/`chatgpt-*`/`o1|o3|o4`)
  passed with headless `-m` now route to the `openai` provider even when the
  persisted default points elsewhere — parity with the interactive `/model`
  switch (so gpt-5.6 works over ChatGPT-subscription auth in `exec`).

### Removed
- Dead `SessionServices.environment_manager` field (write-only; superseded by
  `turn_environments.environment_manager()` upstream).

### Dependencies
- Dependabot triage (55 alerts): the shipped Rust binary has ~0 actionable live
  vulnerabilities — 41 npm/pip alerts are docs/tooling deps (not in the binary),
  and the Rust dependabot alerts are not corroborated by `cargo-audit` for the
  pinned versions. The sole live `cargo-audit` advisory (`quinn-proto`) is not in
  the built dependency graph.
- Merged Dependabot **#14** (`quinn-proto` 0.11.14 → 0.11.16, clears the phantom
  `RUSTSEC-2026-0185` advisory from `Cargo.lock`) and **#15**
  (`datamodel-code-generator` dev-dep in `/sdk/python`). Post-merge `cargo-audit`
  reports **0 vulnerabilities**.

### Documentation
- New [`docs/ecodex/integrations/model-notes.md`](docs/ecodex/integrations/model-notes.md)
  — cross-model wiring/verdict notes (the deciding axis is auth: OAuth-subscription
  vs API-key; OpenAI subs work via OAuth, Mistral is API-key-only). Records our
  Devstral reliance (best non-OpenAI model in ecodex-lab) and the OpenRouter
  caching caveat (unreliable/expensive → prefer provider-direct).
- Refreshed `MISTRAL_SOVEREIGN.md` (Le Chat subs ≠ API access; current Devstral 2
  / Small 2 slugs). Drift fixes: fake `devstral-2-latest` → `devstral-latest`
  (config default + curated registry), broken `empirica mcp` → `empirica-mcp`
  ref, stale `ECODEX_VERSION` install example → `v0.146.0`.

## [0.145.0] - 2026-07-24

### Changed
- **Version scheme now tracks the upstream codex base version.** ecodex jumps
  from `0.2.7` to `0.145.0` — the [openai/codex](https://github.com/openai/codex)
  release this build is derived from. This is *not* a leap in ecodex features;
  it aligns the version ecodex reports as its client version so OpenAI's backend
  (which gates models on the Codex client version) accepts it. Going forward,
  releases are `0.145.x` (ecodex patches on this base), then the new base
  (`0.146.x`, …) on each upstream re-sync. `ecodex --version` now reports
  `0.145.0`.

### Fixed
- **gpt-5.6 (and gpt-5.5 / gpt-5.4) now work on the OpenAI-direct path.** The
  ChatGPT-Codex backend was rejecting requests with `400 "requires a newer
  version of Codex"` because ecodex reported its fork version (`0.2.x`) as the
  client version — below OpenAI's per-model gate. The version-scheme change
  above makes ecodex report the codex base version, which clears the gate;
  live-verified over ChatGPT-subscription auth. Fixes #9.
- **Homebrew / install plumbing** (thanks **@FrancisFerrero**, #11):
  `sync-homebrew.sh` now runs on stock macOS bash 3.2 (was broken by a bash-4
  `declare -A`); `release.sh --publish-homebrew` generates the prebuilt formula
  via `sync-homebrew.sh` instead of a divergent source-build formula that
  dropped the plugin + translator binaries; and `install.sh`'s dependency
  preflight no longer short-circuits the `curl`/`tar`/`uname` checks on Linux.

### Dependencies
- Bump `gix` 0.81.0 → 0.83.0 (#10).

## [0.2.7] - 2026-07-24

### Fixed
- **gpt-5.6 (and all bare frontier OpenAI) models returned a 404 when selected
  from `/model`.** The picker changed only the model name, never
  `model_provider`, so an OpenAI-family preset selected while a custom provider
  (deepseek by default) was active was sent to the wrong endpoint. The provider
  now resolves on selection (`provider_for_model()`) and switches alongside the
  model — in-session hot-swap plus persisted — routing bare `gpt-5.x` / `o*` ids
  to the built-in `openai` provider. This wires the last mile of the existing
  T78 hot-swap pipeline (`provider_for_slug` was dead code).

### Added
- **Strict-mode discipline defaults now apply on every install path.** The
  `EMPIRICA_SENTINEL_*` calibration-loop defaults (bootstrap-before-praxic,
  compact-invalidation, 30-minute CHECK expiry, calibration feedback) were
  previously exported only by the source-build wrapper, so `curl`/Homebrew/
  `cargo install`/manual-binary users silently ran with strict mode OFF — the
  value-prop over stock codex absent on the paths people actually use. The
  `ecodex` binary now defaults them at startup (`arg0`, `${VAR:-true}` so a real
  env var or `.env` still wins). Non-blocking by design; the sentinel's
  crash-handling stays fail-open so a rare gate glitch never blocks work.
- **`[model_providers.openai]`** in the bundled default config — frontier models
  are a first-class `/model` option (open-weights stays the lead, not a lock-out).

### Documentation
- **Trajectory-wide docs/code alignment audit.** Rewrote `providers.md` around
  the translator (upstream removed `wire_api="chat"`; chat providers route via
  `:18080`); corrected `api/hooks.md` (live-hook status table + two-layer
  fail-closed firewall semantics + `EMPIRICA_HOOKS_DIR` resolution); refreshed
  `hook-events-roadmap.md` (11 upstream + 2 divergent events; `Feature::PluginHooks`
  removed); fixed `api/mcp.md` (`mcpServers`, `empirica-mcp`), `api/skills.md`
  (`diagnose`/`onboard` skills + the `pinned` field), `discipline-strengthening.md`
  (`requirements.toml`, arg0 mechanism, 30-min expiry), `epistemic-llms.md`
  (12 curated entries), and the README version stamp.

## [0.2.6] - 2026-07-22

### Added
- **gpt-5.6 model family** via a 146-commit upstream re-sync
  (`bed0c5e74c..upstream/main`). Our prior merge base predated gpt-5.6, so users
  selecting it hit "asking for a newer upstream binary"; ecodex now carries the
  `gpt-5.6-sol` / `gpt-5.6-terra` / `gpt-5.6-luna` / `gpt-5.6-pro` registry
  entries plus the protocol/model-info currency they depend on. 12 conflicts
  resolved preserving the ecodex L3 surface: `pinned` skills ported into the new
  upstream `codex-skills` crate (upstream extracted `SkillMetadata` out of
  `core-skills`), `writable_git` adapted to the new `FileSystemSandboxEntry`
  constructor, and the T78 `ArcSwap<ModelClient>` hot-swap realigned to the
  updated `ModelClient::new` signature.
- **Prebuilt-binary install pipeline** — non-devs can now install without a Rust
  toolchain or a 10–25 min compile:
  - `.github/workflows/release.yml` cross-builds stripped binaries for macOS
    (arm64/x64) and Linux (arm64/x64, glibc) on every `v*.*.*` tag and
    attaches per-target `.tar.gz` + `.sha256` to the release.
  - `scripts/install.sh` — `curl … | bash` one-liner that detects your platform,
    downloads the matching tarball, verifies its checksum, and installs to
    `~/.local/bin`.
  - The Homebrew formula now **downloads the prebuilt binary** instead of
    `cargo install` (`packaging/homebrew/ecodex.rb` + `scripts/sync-homebrew.sh`
    to fill per-target checksums from a release).

### Changed
- **Install docs are now prebuilt-first + honest** (README + `docs/ecodex/INSTALL.md`).
  The install script and Homebrew are marked "no compile"; the stale
  Linux-x86_64-only "Direct binary" table is corrected to the full macOS+Linux
  arm64/x64 matrix. The cargo + source-build paths are clearly labelled as the
  developer (compiles) paths.

### Fixed
- Silenced 3 cosmetic startup warnings (bundled-empirica `SessionEnd` timeout
  clamp now debug-logs; TUI update-check + Homebrew-cask URLs point at
  `EmpiricaAI/ecodex`, killing the false "update available" banner).

## [0.2.5] - 2026-07-20

### Added
- **Upstream codex sync 2026-07** (`bed0c5e74c`): 674-commit forward-port of
  openai/codex onto ecodex's plugin layer. Notable new upstream surface now
  carried: the `SessionEnd` hook event, `cloud` / `exec-server` /
  `remote-control` subcommands, `features` flag inspection, paginated
  thread-history legacy views, audio output for dynamic tools + code mode, the
  `use_responses_lite` request path, and UUIDv7/InputAudio protocol additions.
  All ecodex integrations re-reconciled against the new session semantics (the C
  tool-fix, T78 `ArcSwap<ModelClient>` hot-swap, pinned skills, native
  ntfy/monitor, curated L3 model registry, `writable_git`). The merge's biggest
  hazard — ecodex and upstream *independently* adding `SessionEnd` — was
  de-duplicated across the hook engine/schema/registry (upstream's form kept;
  ecodex-only `TaskCompleted` + `PostToolUseFailure` preserved).
- **Event-driven mesh wake→act loop.** A mesh-woken practitioner now polls its
  inbox and reacts autonomously instead of greeting/orienting. On a doorbell
  wake the native ntfy listener polls the inbox itself and inlines the actual
  messages into the wake notice — taking per-model instruction-obedience off the
  critical path — and the SessionStart hook leads with pending mesh messages
  rather than a greeting. Verified model-agnostic across GLM-5.2, Kimi-K2.6, and
  MiniMax-M2.7.
- **`writable_git` sandbox flag** (`[sandbox_workspace_write] writable_git`,
  default `false`). Lets trusted/autonomous projects `git commit` while the
  workspace-write sandbox stays on: it registers an explicit `.git` write rule
  that suppresses the default `.git` read-only protection. `.agents`/`.codex`
  remain read-only. Default-off preserves the existing protection everywhere.
- **Cargo target-dir disk guard** (`scripts/cargo-cache-guard.sh`) —
  threshold-gated, build-safe pruning of Rust build artifacts (never runs while
  a build is active; only removes regenerable artifacts). Wired into the
  post-build install step and a periodic cron.

### Fixed
- **Local / llama.cpp providers rejected every turn** with `'type' of tool must
  be 'function'` (Task C). ecodex sent its OpenAI-builtin tool schemas
  (`web_search`, `namespace`/mcp, `tool_search`) to providers that only accept
  plain function tools, so a fresh local model couldn't complete a single turn.
  Added `ModelProviderInfo.supports_openai_builtin_tools` (default `true`; `false`
  for OSS/llama.cpp providers) and `filter_tools_for_provider`, which drops the
  non-function `ToolSpec` variants for those providers before serialization.
  Function + freeform tools pass through untouched; order preserved. Verified
  end-to-end against the local lab (the rejection error cleared). (`b15060be30`)
- **The Sentinel gated the receive-side mesh CLI.** `empirica mailbox
  poll`/`show`/`reply`/`archive` were missing from the Sentinel's tiered
  whitelist, so a mesh-woken idle practitioner was denied *"No open transaction"*
  the moment it tried to check its inbox. Added (`poll`/`show` → Tier 1,
  `reply`/`archive` → Tier 2); converged with empirica canonical.
- **Hook `additionalContext` dumped to the terminal.** The EWM protocol block and
  other hook context rendered as a wall of developer-role text every
  session/turn. It is now injected silently (the model reads it from history; the
  screen stays clean). Gate/deny reasons stay visible.
- **Proposal IDs were truncated in the SessionStart inbox-lead** (`[:26]`), which
  broke `empirica mailbox reply --parent-id`. Full IDs are now shown.

### Changed
- **Re-vendored the empirica hooks to 1.12.28** (`31aa4731f4`, via
  `f0d96db758` for 1.12.27). `session-init.py` now carries empirica's
  split-brain project-persistence fix (PR#357): explicit `--project-id` pinning
  at session create, headless-gated `active_work.json` read, trajectory_path
  healers that tolerate both `<root>` and `<root>/.empirica` forms, and a loud
  `split_brain_corrected` signal instead of a silent heal. A de-Claude pass
  genericized the model-facing hook/skill prose flagged by `setup-codex.py`.
- Re-vendored the empirica hooks to canonical `@1cefa8df3`: SessionStart
  inbox-lead, arm-by-replacement monitor management, terse EPP pushback pointer,
  and the full `sentinel-gate.py`.

## [0.2.4] - 2026-07-02

### Fixed
- **The firewall was dark on every fresh install.** The plugin's `hooks.json`
  carried a top-level `_comment` doc field, but codex's `HooksFile` parser is
  `deny_unknown_fields` — so it rejected the whole file and **no hooks ran**
  (no Sentinel, no session init). v0.2.3 shipped with this. The field is
  removed; every hook loads.
- **`permissionDecision:allow` spam on every allowed tool.** codex's PreToolUse
  contract only accepts `deny` (with a reason); a bare `allow` is "unsupported"
  and fails open with a noisy `hook (failed)` line. The sentinel's allow path
  emitted it on every noetic tool call. The translate layer now **omits**
  `permissionDecision` when the gate allows, so codex proceeds cleanly.
- **A fresh model couldn't bootstrap its own session.** `session-init` emits the
  new session_id + a ready-to-fill PREFLIGHT template as
  `hookSpecificOutput.additionalContext`, but the SessionStart translator read
  only the flat Claude-Code `context` field and dropped it — so the model never
  learned its session_id and couldn't open a transaction. The translator now
  reads the codex-native nested shape.
- **Practitioner identity is now carried into the sandboxed shell.** empirica
  keys per-practitioner calibration/Brier off `EMPIRICA_INSTANCE_ID`, which the
  plugin set for hook subprocesses only. When the model ran `empirica ...` from
  the sandboxed shell, the exec path injected `CODEX_THREAD_ID` but not
  `EMPIRICA_INSTANCE_ID`, so empirica resolved a `None` practitioner — breaking
  `project_path` resolution and per-thread calibration. The exec env now mirrors
  the codex thread id as `EMPIRICA_INSTANCE_ID` (the thread id **is** the
  practitioner id).

### Changed
- **Cortex mesh auth is opt-in and automatic for mesh installs.** The `ecodex`
  wrapper exports `CORTEX_API_KEY` from `~/.empirica/credentials.yaml` when
  present, so mesh installs authenticate regardless of shell rc. OSS-only users
  (no cortex key) are unaffected.
- **Org migration `Nubaeon` → `EmpiricaAI`.** Repo, Homebrew tap, and
  documentation URLs now point at the canonical `EmpiricaAI` org
  (`brew install EmpiricaAI/tap/ecodex`, `github.com/EmpiricaAI/ecodex`). Old
  `Nubaeon` URLs redirect.

## [0.2.3] - 2026-06-25

### Fixed
- **Firewall now fails CLOSED on a broken gate.** The PreToolUse Sentinel
  firewall previously let a tool call through if the gate *ran but exited an
  unexpected code* (e.g. a Python traceback → exit 1) or *could not be spawned*
  — codex treats any exit code other than 2 as allow. A broken firewall now
  re-emits as a deny (exit 2 + stderr); only a genuinely **absent** (uninstalled)
  gate still fails open, so an un-gated install isn't bricked.
- **Advisory `ask` no longer fails open.** codex has no PreToolUse `ask`
  decision (it treats `ask` as unsupported and runs the tool). The empirica gate
  emits `ask` for an advisory carry-over-INVESTIGATE nudge, which therefore
  leaked genuinely-praxic tools through. The translate layer now normalizes
  `ask` → `deny` at the codex boundary (the gate's reason is preserved; the
  upstream CC gate keeps `ask` for its interactive human-override path).
- **Reason-less deny guard.** codex fails a `deny` open when it carries no
  reason; every translated deny is now guaranteed a non-empty reason.

### Added
- **Vendored-firewall drift-guard** (`scripts/check_vendored_firewall.py` + CI
  job): asserts the vendored gate retains its security-critical invariants (the
  recovery escape hatch, codex-native `permissionDecision` emission) so a future
  re-vendor or edit can't silently drop them. Invariant-presence check, not a
  byte-diff (the vendored hooks are intentionally genericized).
- **End-to-end firewall guard tests**: encode codex's block contract and assert
  the sentinel → translate → codex chain blocks for every decision that must
  block — the regression net for both the v0.2.0 silent break and the `ask`
  fail-open.

## [0.2.2] - 2026-06-24

### Fixed
- **empirica MCP server now actually starts** (`f6525b23f2`): the plugin's `mcp_servers.json` launched `empirica mcp`, which is not a valid subcommand — so even with v0.2.1's manifest `mcpServers`-key fix, the empirica MCP server never started. The real server is a separate binary, **`empirica-mcp`**. Runtime-verified via an MCP `initialize` handshake (`serverInfo: empirica 1.27.1`, tools capability). The `mcp__empirica__*` tools are now reachable in ecodex.

### Changed
- **Curated ecodex CI** (`ddb9bb1d76`, `de8fe8b95c`): replaced openai/codex's inherited CI workflows — which tested codex's *repo invariants* (TUI↔core boundary, Bazel/Cargo clippy parity, npm staging from openai's own release runs, README ASCII house-style) and didn't even run cargo, so ecodex's own code went untested on push — with a lean CI that builds + tests the crates ecodex owns (`codex-empirica-plugin`, `codex-empirica-translator`) on the pinned 1.95.0 toolchain. Removed 6 inherited openai workflows; the new CI immediately caught + fixed an env-var-race test flake.

## [0.2.1] - 2026-06-24

### Fixed
- **Sentinel gating restored** (`83c635e9b4`) — the headline fix. In v0.2.0 the PreToolUse firewall did **not** actually block tool calls: the plugin's hook-output translation layer (added in T81 to strip `suppressOutput`) read only the legacy top-level `decision` field, so the sentinel's `hookSpecificOutput.permissionDecision: "deny"` was silently dropped and praxic actions ran despite a deny — model-agnostic. `translate_pre_tool_use` now carries the codex-native `permissionDecision` (`allow`/`deny`/`ask`) through, maps legacy `block`/`approve` → `deny`/`allow` (codex's enum rejects `block`/`approve`), and pulls the reason from either shape. Covered by regression tests on the exact sentinel output shape, and runtime-confirmed (a praxic tool with no open transaction is denied end-to-end).
- **empirica MCP server now loads** (`83c635e9b4`): the plugin manifest declared `mcp_servers` (snake_case) where codex's `camelCase` manifest schema expects `mcpServers`; the key silently resolved to `None`, so the `mcp__empirica__*` tools were unavailable.
- **`tar` 0.4.45 → 0.4.46** (`a4902bca42`): upstream archive-extraction security fix; `tar` ships in the binary via the plugin archive-extraction path.

### Changed
- **De-Claude pass on the always-on skills + scanner** (`4cf4fa754d`): the pinned `epistemic-persistence-protocol` and `epistemic-transaction` skills (injected into model context every session) no longer refer to the running model as "Claude" / "Claude Desktop" / "Claude Code Tasks" — ecodex runs non-Claude models. The `setup-codex` de-Claude scanner now also covers the `skills/` directory (previously an unscanned blind spot).
- **Retired dead Claude-Code-only loop/listener machinery** (`dbe7082801`, −1002 LOC): removed the `loop`/`listener` install+uninstall-pickup hooks (built on `CronCreate`/`/loop`, which don't exist in codex) and the `loop-cron` / `inbox-listener` skills — superseded by the native ntfy listener (`ntfy_listener.rs`) + `session-monitor-arm` + the `empirica loop` CLI. A `setup-codex` skip-list keeps them retired across syncs.
- **Dependabot disabled** (`f9ff24a322`): the inherited openai/codex config scanned the whole upstream dependency surface; security posture for the shipped binary now relies on periodic `cargo audit`.

## [0.2.0] - 2026-06-23

### Added
- **Mistral as the EU data-sovereignty cloud route** (`c2457d0d6e`): adds Mistral (Devstral coding models) as a curated provider tagged `jurisdiction.eu_data_residency`, giving teams under GDPR / EU AI Act constraints a hosted non-US route alongside the existing OpenRouter / direct-API / local options. Wired into `config.toml.default`, `models.curated.json`, and the curated-models registry. See `docs/ecodex/integrations/providers.md`.
- **Harness-integrity guards on the vendored hook layer** — three of empirica's integrity checks, adapted for ecodex's vendored Python hooks:
  - **SQL schema-reference guard** (#1, `7d79941a6f`): a test that fails if the vendored hooks reference DB columns/tables absent from the schema, catching schema drift between empirica and the vendored copy before it ships.
  - **Import-budget gate** (#3, `7d620f2a5a`): bounds the import surface of the hot-path hook scripts so a heavyweight import can't silently regress per-call latency.
  - **Compliance crosswalk** (#4, `56aa7d4c20`): a published asset mapping ecodex's controls to EU AI Act / GDPR / ISO 42001 obligations (`docs/ecodex/positioning/compliance-crosswalk.{md,html}`).

### Changed
- **2026-06 upstream codex sync merged** (`a0208269ca`, `0befb393f3`): large forward-port of openai/codex onto ecodex's plugin layer. Notable upstream surface now carried includes per-turn and thread-level multi-agent mode, remote exec-environment connection lifecycle + snapshots, token-budget-driven compaction (with budget-expiry turn aborts), UUIDv7 context-window lineage IDs, indexed/cached web-search modes, protected-resource OAuth discovery, and a clock current-time tool. ecodex's integrations (plugin writable-roots, provider hot-swap, the `monitor` tool) were re-reconciled against the new session semantics.
- **PR#138 sentinel rush-guard fix re-vendored** (`d31ef316b5`): re-syncs 25 drifted hook/lib/script files from empirica `develop`, landing the rush-guard recovery-verb hoist so check / postflight / `*-log` calls aren't blocked when the noetic window is still fresh.

### Fixed
- **Model picker stuck on single-effort curated models + unsent queued input** (`f6657fa948`): the TUI treated a single supported reasoning-effort as "no choice" with the wrong comparison (`== 1` rather than `<= 1`), wedging the picker for curated models that expose one effort level, and could drop queued input.
- **Release-gate test reconciliation** (`2ee947032b`, `5ad69972ce`…`5c8e274879`): app-server integration tests fixed for the merged signatures and ecodex branding — `mcp_server_status` made robust under load via bounded test parallelism (after reverting an ineffective read-timeout bump), `executor_mcp` updated to the `ecodex` binary name, `command_exec` switched to `sh -c` (non-login shell) to avoid login-profile network-probe noise, and plugin-manifest test fixtures gained the upstream-added `statusline` / `writable_roots` / `pinned` fields.
- **Compliance report green (11/11, score 1.0)** (`2ee947032b`): added a minimal `pyproject.toml [tool.ecodex] version` mirror so the Python-centric `release_chain` check reads a true version for the Rust workspace, excluded the positioning visual-gen scripts from lint, and refactored (rather than config-dodged) the SQL schema-reference test's complexity violation.

## [0.1.0] - 2026-06-02

### Added
- **L3 model registry — curated seed + provider discovery** (`codex-models-manager` + `cli`, commits `aec472f4b8` / `db37c97461` / `b93d47da5c`): ecodex now ships a curated model registry so the picker is useful out of the box. Three-layer slug resolution (`model_info_from_slug`): exact-curated entry (bundled `models.curated.json` ∪ `~/.codex/models.user.json`) → family-prefix table → generic fallback. Lean seed schema (curated/epistemic fields only — context, tools, `reasoning.supported`, routes, `jurisdiction`, `calibration_tier`, `last_verified`); codex-runtime fields inherited from the runtime template at `enrich()` time. Seed: 11 entries (8 deep-research 3-vote-verified non-GPT coding models — Kimi K2.6, Qwen3.7/3.6 Max, DeepSeek-R1, gpt-oss 120B/20B, Qwen3-Coder-30B, GLM-5.1, MiniMax-M2.7 — plus 2 EU-sovereignty Mistral Devstral entries tagged `jurisdiction.eu_data_residency`). New `ecodex models list` (show resolved registry) and `ecodex models refresh [--provider ID] [--dry-run] [--no-filter]` (probe each `[model_providers.*]` `/v1/models`, curated-families filter + non-coding/unstable-variant exclusion + latest-per-line collapse, write `models.user.json`). Discovery proven live (OpenRouter + local: 366 discovered → 81 kept). `calibration_tier` ships `unmeasured` for every entry by design — populated from grounded usage, never asserted. Local serving backends documented + exemplified: Ollama/LM Studio (built-in), llama.cpp `:8080` + vLLM `:8000` (added to `config.toml.default`). See `docs/ecodex/integrations/model-registry.md`. 43/43 models-manager tests.
- **Native ntfy mesh wake-listener** (`codex-rs/core/src/ntfy_listener.rs`, branch `feature/native-ntfy-listener` merged `54bf8b6ea6`): native Rust held-connection ntfy stream loop (reqwest, reconnect/backoff, doorbell wake via `inject_response_items` mirroring `monitor.rs`) + session-boot wiring (creds-gated, `cfg!(test)`-guarded) + shutdown abort. Decouples the mesh push transport from the empirica Python CLI so ecodex wakes on mesh events natively. Config + credentials loader, subscribe-URL builder, ai_id resolution. codex-core 1826/0 (+14 listener tests).
- **Translator multi-upstream router** (`codex-empirica-translator`, commit `dcec5b4099`): one translator process now serves N upstream providers, routing per-request via first-match-wins glob on the incoming Responses request's `model` field. New `--upstreams-config <TOML>` flag; existing single-upstream flags preserved for backwards compatibility. Sample config at `examples/upstreams.toml` covers Kimi (Anthropic mode), DeepSeek/Qwen/GLM/Anthropic/OpenRouter as commented templates. New `Upstream` + `UpstreamRouter` public API. `/healthz` now lists configured upstreams inventory. 33/33 tests pass.
- **Plugin multi-script fan-out** (`codex-empirica-plugin`, commit `630b7b2ab7`): empirica plugin now mirrors Claude Code's `~/.claude/settings.json` multi-handler-per-event wiring. New `run-hook EVENT SCRIPT.py` generic dispatcher subcommand; `hooks.json` declares sibling scripts per event (UserPromptSubmit fires 6 scripts, SessionStart 4, PostToolUse 2). Closes the "compulsion gap" where tool-router.py's siblings (`context-shift-tracker`, `loop/listener install/uninstall pickups`) were never firing. Vendored previously-missing `session-monitor-arm.py`.
- **Hook event schema additions** (`codex-rs/protocol/src/protocol.rs` + 12 other files, commit `7bcf85c3b8`): `HookEventName` enum extended with 7 new variants matching CC's wider surface — `PreCompact`, `PostCompact`, `SessionEnd`, `SubagentStart`, `SubagentStop`, `TaskCompleted`, `PostToolUseFailure`. Plugins can declare handlers in `hooks.json` today.
- **TaskCompleted dispatch site** (`codex-rs/hooks/src/events/task_completed.rs` + 6 wiring sites): first of the 7 PR2 dispatch sites. Informational hook fires at the normal agent-done lifecycle point (`codex-rs/core/src/session/turn.rs:570`, after Stop's continuation flow, before the legacy AfterAgent notify). Plugin handlers attach POSTFLIGHT-enforcement here without changing Stop semantics. Pattern proven for the remaining 6 events — see `docs/ecodex/hook-events-roadmap.md` "Dispatch pattern (minimal sibling)" section.
- **PostToolUseFailure dispatch site** (`codex-rs/hooks/src/events/post_tool_use_failure.rs` + 7 wiring sites): second PR2 dispatch site. Fires when a tool invocation fails (non-zero exit, exception, timeout) — sibling to `PostToolUse` which only fires on success. Dispatch at `codex-rs/core/src/tools/registry.rs:434`. Payload: tool_name + tool_input + error_message + duration_ms. Plugin handlers attach dead-end-logging here.
- **PreCompact + PostCompact dispatch sites** (`codex-rs/hooks/src/events/{pre,post}_compact.rs` + 9 wiring sites): third and fourth PR2 dispatch sites. Both fire from `codex-rs/core/src/tasks/compact.rs:CompactTask::run` — the single entry point that branches into the three compaction implementations (local/remote/remote_v2). PreCompact awaits synchronously before compaction runs (natural block via `.await` — no continuation/should_block semantics needed). PostCompact fires after with `success: bool`. Plugins snapshot epistemic state to `~/.empirica/breadcrumbs` on PreCompact, restore on PostCompact.
- **SessionEnd dispatch site** (`codex-rs/hooks/src/events/session_end.rs` + 7 wiring sites): fifth PR2 dispatch site. Fires at the start of `shutdown()` in `codex-rs/core/src/session/handlers.rs`, before `abort_all_tasks`. Plugin handlers run final POSTFLIGHT + capture session snapshot + curate the rollout while history/tasks/MCP are still alive. Payload carries `turn_count` so plugins can apply session-summary thresholds.
- **SubagentStart + SubagentStop dispatch sites** (`codex-rs/hooks/src/events/subagent_{start,stop}.rs` + 9 wiring sites): sixth and seventh PR2 dispatch sites. SubagentStart fires in the parent session after `spawn_agent` tool succeeds (`codex-rs/core/src/tools/handlers/multi_agents/spawn.rs:~176`). SubagentStop fires in the subagent's own session when it calls `report_agent_job_result` (`codex-rs/core/src/tools/handlers/agent_jobs/report_agent_job_result.rs:handle()`). Asymmetric session contexts reflect codex's threading model — plugins correlate parent→child via `child_thread_id` (Start) + `session_id` (Stop).
- **`monitor` tool primitive** (`codex-rs/core/src/monitor.rs` + tool handler + spec registration, commit `5a1ae1658c`): new agent-callable tool that arms a watch on a background subprocess. On each line matching the supplied regex, a `<task-notification>` message is injected into the agent's pending input via `Session::inject_response_items` — sub-second wake on background events. Parity with Claude Code's `Monitor` tool. Bundled spawn+watch in a single tool call (one atomic API). Per-session registry on `SessionServices`; `shutdown()` aborts all entries. Closes the wake-on-event gap that prevented non-Claude models from participating fully in the Empirica AI mesh. See `docs/ecodex/monitor.md`.
- **Inherited-transaction-bug fix** (`codex-rs/codex-empirica-plugin/assets/hooks_scripts/hooks/session-init.py`, commit `b8c9f02ece`): SessionStart now auto-postflights orphaned open transactions with reason `session-pickup auto-close` instead of silently adopting them. Vectors are carried forward from the orphaned state with `completion=1.0`. Prevents cross-session calibration corruption (previous adoption logic continued the old measurement window across unrelated work). Fallback to legacy adoption on auto-postflight failure preserves data.
- **Statusline sync from CC vendored copy** (`codex-rs/codex-empirica-plugin/assets/hooks_scripts/scripts/statusline_empirica.py`, commit `8f2ee46b5c`): pulls in three CC improvements ecodex was missing — praxic-phase emoji changed `⚙` → `🔨` (east-asian-width fix preventing digit overlap on some terminals), threshold info no longer rendered in live statusline (Sentinel-scoped, not actionable mid-call), caller-side threshold fetch removed (saves a DB round-trip per render tick).

### Configuration (no code change)
- **Cortex MCP server wiring guidance for `~/.codex/config.toml`**: ecodex agents can now reach the same `mcp__cortex__*` tools that CC sessions use by adding a `[mcp_servers.cortex]` block with the streamable_http transport and a bearer-token env var. Documented in `docs/ecodex/cross-ai-mesh.md`. With the new `monitor` tool above, this completes the cross-AI mesh story — ecodex participates as a first-class peer.

### Notes
- Goal `f0004294` complete: **7/7 PR2 dispatch sites shipped** this session. All 7 hook events declarable in `hooks.json` AND wired to fire at their lifecycle points. Plugin authors can attach handlers and they will execute.
- Cross-AI mesh participation now structurally complete in ecodex: cortex MCP integration (call mesh tools) + `monitor` primitive (wake on mesh events) + all PR2 dispatch sites (lifecycle hook coverage). Demonstrating an end-to-end mesh interaction between a CC session and an ecodex session running a non-Claude model is the open-source proof point that empirica is a cross-platform layer, not a Claude-specific framework.

## [0.0.1] - 2026-05-10

### Added
- **Tx-BC** (`scripts/release.sh`): Phase 1 of the release pipeline — version bump, CHANGELOG roll, commit, tag. Replaces the prior placeholder stub.
- **Tx-BB**: rustdoc on `codex-empirica-plugin` (47% → 100%) and `codex-empirica-translator` (56% → 64%); overall owned-crate docs coverage 53.6% → 75.0%.
- **Tx-BA** (`empirica rust-docs-assess`): Rust-aware docstring-coverage measurement on Cargo.toml workspace members. Replaces docpistemic for forks where Python-discovery inflates the denominator with upstream noise.
- **Tx-AY**: `[features] plugin_hooks=true` + `plugins=true` seeded by `install.sh` on first install. Cargo.toml recognized by empirica's repo_hygiene `version_file` check.
- **Tx-AW** (`scripts/install.sh`): `--fast` flag (T79) flips builds to `[profile.fast-release]`. Idempotent `[features]` block append for existing configs. `rm`-then-`cp` pattern dodges ETXTBSY on running ecodex sessions. Post-install `pgrep` warning when in-flight sessions need restart.
- **Tx-AT**: empirica plugin auto-trusted on first install via `ECODEX_AUTO_TRUSTED_PLUGIN_IDS` allowlist in upstream's hook discovery (codex-rs/hooks/src/engine/discovery.rs). Restores pre-PR-#20321 first-install runnability.
- **Tx-AO**: upstream codex sync — 162 commits forward-ported. T78 `ArcSwap<ModelClient>` hot-swap pattern preserved against upstream's reverted `client_session` shape.
- **Tx-AI**: plugin manifest `writableRoots` contribution surface. Plugins declare cross-cwd writable scope; codex's SandboxPolicy honors them at session bootstrap.
- **Tx-AG**: investigation-proportionality budget enforcement. `tool-router.py` arms a per-session counter on hypothesis-bearing prompts; `sentinel-gate.py` denies Read/Grep/Glob after the configured limit (default 5) until the next user prompt resets.
- **Tx-AJ**: `EMPIRICA_SENTINEL_FAIL_CLOSED` env opt-in for hardened deployments — outermost catch flips from fail-open allow to fail-closed deny.
- **CONTRIBUTING.md**: three-layer contribution model (L1 codex foundation / L2 empirica plugin / L3 ecodex-specific) with concrete routing.
- **docs/ecodex/INSTALL.md**: prerequisites, --user vs --system, providers config, hot-swap semantics, idempotent reinstall.

### Changed
- **README.md**: sharper transaction-lifecycle phrasing (PREFLIGHT / CHECK / POSTFLIGHT defined inline with the noetic↔praxic distinction). New Glossary section. Relationship-to-codex section now names the one upstream patch we maintain (Tx-AT allowlist).

### Fixed
- **Tx-AU**: workspace test fixtures resolved post-Tx-AO — `TurnStartParams` literal in v2/tests.rs gained `model_provider`; `LoadedPlugin` test fixture gained extension fields; 7 conflict markers in core-skills/loader_tests.rs resolved.
- **Tx-AV**: `cargo clippy --workspace --all-targets` from 28 errors → 0 after rust 1.93's stricter lints landed via the upstream sync.

## [0.0.0]

Pre-release development. Not yet versioned. The full pre-versioning history is in the git log and on the [build/v1-plugin branch](https://github.com/EmpiricaAI/ecodex/commits/build/v1-plugin).

[Unreleased]: https://github.com/EmpiricaAI/ecodex/compare/v0.177.5...HEAD
[0.177.5]: https://github.com/EmpiricaAI/ecodex/compare/v0.177.4...v0.177.5
[0.177.4]: https://github.com/EmpiricaAI/ecodex/compare/v0.177.4...v0.177.4
[0.175.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.175.0...v0.175.0
[0.174.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.174.0...v0.174.1
[0.174.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.174.0...v0.174.0
[0.172.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.172.0...v0.172.0
[0.170.3]: https://github.com/EmpiricaAI/ecodex/compare/v0.170.2...v0.170.3
[0.170.2]: https://github.com/EmpiricaAI/ecodex/compare/v0.170.1...v0.170.2
[0.170.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.170.0...v0.170.1
[0.170.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.170.0...v0.170.0
[0.167.2]: https://github.com/EmpiricaAI/ecodex/compare/v0.167.1...v0.167.2
[0.167.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.167.0...v0.167.1
[0.167.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.167.0...v0.167.0
[0.164.2]: https://github.com/EmpiricaAI/ecodex/compare/v0.164.1...v0.164.2
[0.164.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.164.0...v0.164.1
[0.164.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.160.5...v0.164.0
[0.160.5]: https://github.com/EmpiricaAI/ecodex/compare/v0.160.4...v0.160.5
[0.160.4]: https://github.com/EmpiricaAI/ecodex/compare/v0.160.3...v0.160.4
[0.160.3]: https://github.com/EmpiricaAI/ecodex/compare/v0.160.2...v0.160.3
[0.160.2]: https://github.com/EmpiricaAI/ecodex/compare/v0.160.1...v0.160.2
[0.160.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.160.0...v0.160.1
[0.160.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.160.0...v0.160.0
[0.157.8]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.7...v0.157.8
[0.157.7]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.6...v0.157.7
[0.157.6]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.5...v0.157.6
[0.157.5]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.4...v0.157.5
[0.157.4]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.3...v0.157.4
[0.157.3]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.2...v0.157.3
[0.157.2]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.1...v0.157.2
[0.157.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.0...v0.157.1
[0.157.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.157.0...v0.157.0
[0.154.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.154.0...v0.154.0
[0.153.4]: https://github.com/EmpiricaAI/ecodex/compare/v0.153.4...v0.153.4
[0.152.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.152.0...v0.152.0
[0.149.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.149.0...v0.149.0
[0.147.2]: https://github.com/EmpiricaAI/ecodex/compare/v0.147.1...v0.147.2
[0.147.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.147.0...v0.147.1
[0.147.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.147.0...v0.147.0
[0.146.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.145.0...v0.146.0
[0.145.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.7...v0.145.0
[0.2.7]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.6...v0.2.7
[0.2.6]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.5...v0.2.6
[0.2.5]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/EmpiricaAI/ecodex/compare/v0.0.1...v0.1.0
[0.0.1]: https://github.com/EmpiricaAI/ecodex/compare/v0.0.0...v0.0.1
[0.0.0]: https://github.com/EmpiricaAI/ecodex/releases/tag/v0.0.0
