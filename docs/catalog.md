# Component Catalog

## Context Canvas package

- Path: `packages/context-canvas/`
- Purpose: keep concise task state in JSON while large evidence lives in
  `refs/tc_NNN.md` files.
- Good for: long debugging sessions, code review, research, multi-tool tasks.
- Capture safety: same-session updates are serialized, canonical files use
  atomic replacement, and search can report a malformed canvas while continuing
  through readable evidence refs.
- Not for: storing secrets, private memories, or permanent project knowledge.

## Context Canvas MCP sidecar

- Path: `scripts/context_canvas_mcp_server.py`
- Purpose: expose the Task Canvas package to Hermes Agent through native MCP.
- Tools: `canvas_start`, `canvas_recent`, `canvas_add_ref`, `canvas_record`,
  `canvas_upsert_node`, `canvas_read`, `canvas_search`, `canvas_closeout`.
- Usability contract: node kind/status values are exposed as MCP schema enums;
  validation errors repeat the allowed values, and `canvas_recent` can recover a
  session id by recency or a title/goal substring after context loss.

## Context Canvas Autopilot archive

- Path: `plugins/context-canvas-autopilot/`
- Status: retired broad post-tool capture experiment; production runtime is
  forced to `off` and new installations should not enable it.
- Retained for: source inspection, historical evidence interpretation, and
  regression checks for redaction, data-URL handling, integrity, and fail-open
  hook behavior.
- Historical helpers: `scripts/context_canvas_v2_replay.py` and
  `scripts/context_canvas_v2_soak_report.py`. Their output carries no product or
  rollout authority.

## Qdrant scripts

- Path: `scripts/qdrant_*.py`, `scripts/qdrant_refresh_sessions_index.sh`,
  `scripts/qdrant_bounded_start_restart.sh`, and
  `scripts/qdrant_restart_calibration.sh`
- Purpose: index selected Hermes skills and recent user/assistant session text
  into local Qdrant collections, then check that recall is still live after
  scheduled refreshes or container restarts.
- Default collections: `hermes_skills_multilingual_v1` and
  `hermes_sessions_recent_multilingual_v1`.
- Data handling: skill indexing skips hidden catalog directories and
  lifecycle-marked inactive skills; session indexing skips system prompts and
  tool outputs by default, redacts common secret patterns, and supports dry-run
  previews.
- Health checks: the watchdog is quiet when collections are green; the bounded
  start/restart helper can bring a local Docker-backed Qdrant container back up;
  the restart calibration wrapper records Docker `StartedAt` and reruns the
  watchdog after a container restart before trusting recall.

## Skills

- Path: `skills/context-canvas-memory/SKILL.md`
- Path: `skills/context-canvas-reflection/SKILL.md`
- Path: `skills/qdrant-recall-sidecar/SKILL.md`
- Purpose: teach Hermes Agent when to use the harness and what pitfalls to avoid.
- Context Canvas boundary: the memory skill owns deliberate maps and evidence
  offload; the reflection skill owns one finite trajectory reassessment after an
  observable trigger. Neither skill grants task or external-effect authority.

## Complexity × Bayesian delegation calibrator

- Path: `scripts/delegation_bayes.py`
- Guide: `ops-rules/complexity-bayesian-delegation.md`
- Purpose: score observable task complexity and delegability, compare `direct` with
  the fixed `luna_max` lane, and learn from independently verified outcomes.
- Safety posture: Baton remains the qualitative dispatch brake and the main agent
  owns final integration, validation, and judgment. Hard blockers are
  deterministic; only primary attempts update the posterior.
- Data handling: writes normalized JSONL to an XDG/portable user-state default or
  `BATON_DELEGATION_STORE`; it does not persist raw prompts, logs, paths,
  identities, secrets, or chain-of-thought.

## Prime Agent minion bridge

- Path: `plugins/prime-minion/`
- Guide: `plugins/prime-minion/README.md`
- Technical notes: `docs/technical/prime-minion.md`
- Purpose: run Prime Agent's coding/tool loop as a Hermes minion while OpenAI
  Codex OAuth stays inside a loopback-only Hermes relay.
- Tools: `delegate_minion`, `minion_session_status`, and
  `close_minion_session`.
- Session modes: one-turn ephemeral execution or opaque resumable transcript
  sessions across fresh Prime processes.
- Route contract: current verified provider is `openai-codex`; every task names
  model and effort, and Hermes accepts only matching effective-route readback.
- Safety posture: synthetic per-invocation bearer, provider secrets stripped
  from the child environment, pinned Prime source, canonical workspace binding,
  exclusive session lease, interrupted-state recording without blind replay,
  and main-agent final authority.
- Runtime boundary: Prime is not an OS sandbox and retains the invoking user's
  workspace permissions.

## Ops rules

- Path: `ops-rules/context-canvas-awareness.md`
- Purpose: make standing Hermes coding instructions aware of the two Context
  Canvas skills without duplicating their procedures or requiring Canvas for
  ordinary work.
- Path: `ops-rules/prime-minion-pmo-routing.md`
- Purpose: define main-agent authority, the verified Prime minion execution
  lane, independent-review selection, explicit route readback, and fallback
  behavior when PMO stance is active.
- Path: `ops-rules/public-release-checklist.md`
- Purpose: keep shared tools reusable and safe before a commit becomes public.
- Path: `ops-rules/artifact-handoff-checklist.md`
- Purpose: turn generated images, reports, docs, and bundles into portable
  share-ready artifacts; verify archived note generations independently from
  search-copy storage and semantic recall.
- Path: `ops-rules/scheduled-agent-health-checklist.md`
- Purpose: keep unattended agent jobs quiet on success, specific on failure, and
  backed by tool, full-pipeline deadline, and peak-capacity preflight checks,
  source-level verification, semantic configuration comparisons, and alerts
  attributed to the layer that actually failed. For upstream monitors, use
  [revision-aware source comparisons](../ops-rules/scheduled-agent-health-checklist.md#compare-upstream-revisions-with-verified-source)
  to keep a verified baseline across source moves.
- Path: `ops-rules/sqlite-state-incident-checklist.md`
- Purpose: investigate active SQLite state stores with bounded read-only probes,
  timeline and ownership evidence, recovery-generation classification, and
  explicit observation-versus-repair gates.
- Path: `ops-rules/docs-and-website-update-guide.md`
- Purpose: keep the README, docs, and GitHub Pages site consistent in voice,
  visual tokens, and facts as the toolbox evolves; includes the content sync
  map and verification checklist for public-surface updates.
- Path: `ops-rules/mcp-sidecar-health-checklist.md`
- Purpose: distinguish recovered MCP transport events from sidecar, backend, or
  host failures before restarting services or touching indexed data; preserve
  primary faults through diagnostic and cleanup failures with share-ready output.
- Path: `ops-rules/runtime-cutover-checklist.md`
- Purpose: replace a running agent component through an immutable candidate,
  current-window rollback, a monotonic transaction, and independent runtime
  verification.
