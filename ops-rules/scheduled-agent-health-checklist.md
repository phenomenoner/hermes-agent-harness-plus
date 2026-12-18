# Scheduled Agent Health Checklist

Use this checklist when a Hermes Agent workflow runs from cron, a systemd timer,
a CI schedule, or another unattended runner.

The goal is simple: quiet success, useful failure messages, and checks that prove
the scheduled job really did the work it claims to do.

## 1. Start with the scheduler state

Record the basic state before changing anything:

```bash
hermes cron list --all
hermes cron status
```

If your schedule is outside Hermes Agent, use the equivalent command for that
runner, such as `systemctl --user list-timers`, `crontab -l`, or your CI run
history.

Check:

- the job is enabled in the runner you expect;
- the last run time and next run time match the intended cadence;
- the last status is not the only evidence you use;
- there is not a duplicate job doing the same maintenance under another runner.

## 2. Verify the underlying work, not only the wrapper

A scheduler can report success even when the useful work was skipped, partially
blocked, or validated with the wrong probe. Pair scheduler status with one small
source-level check.

Good examples:

- a refresh job: run the read-only health check for the refreshed index;
- an artifact job: confirm the expected output file exists and renders or parses;
- a sync job: compare the local and remote commit or release marker;
- a watchdog: run its verbose mode once, then its quiet mode.

For an MCP-backed job, pair these checks with the
[MCP Sidecar Health Checklist](mcp-sidecar-health-checklist.md). A reconnect
warning should be followed by a fresh transport test and a real read/query
before any restart or data repair.

Prefer deterministic commands that work in minimal shell environments. Avoid
relying on interactive helpers or notebook-style execution paths inside an
unattended runner.

### Pin verifier tools without changing project state

An unattended shell may not have the same `PATH` or globally installed tools as
an interactive session. Make every required verifier part of the job contract:

- invoke a provisioned project environment through its explicit interpreter;
- use an isolated runner with a reviewed, pinned tool version; or
- run a container image pinned by digest when stronger isolation is warranted.

For a `pyproject.toml` project, `uv run --isolated --no-project` can build a
throwaway environment from explicit local extras without creating a project
virtual environment or lockfile:

```bash
git status --short
uv run --isolated --no-project \
  --with-editable '.[mcp,dev]' \
  --with 'pytest==8.4.2' \
  pytest -p no:cacheprovider -q
git status --short
```

Treat the extras and `8.4.2` as example pins to review and update for your
project. Compare the two status snapshots, not just whether both are empty: a
job may start from an intentionally dirty fixture. If the verifier creates or
changes project files, configure its cache and environment outside the
repository or choose a different runner. Test dependency-injection commands in
a clean clone before scheduling them; project-aware package-manager modes may
synthesize a lockfile or local environment as a side effect.

### Preflight time and storage before producing artifacts

Catch predictable failures before a scheduled job creates partial output. Check
the complete pipeline, not just the command that produces the main artifact:

- verify the required interpreter, imports, and helper tools before generation;
- budget for source scanning, production, integrity checks, restore checks,
  promotion, and any authorized retention step, including cleanup margin;
- distinguish the runner's enforced wall-clock deadline from per-step limits and
  inactivity timeouts. Keep one overall deadline rather than renewing it at each
  phase, and do not raise a shared timeout just to fit one job;
- check available space on each actual staging and destination filesystem.
  Account for peak coexistence of existing recovery points, temporary copies,
  and new output, plus an explicit reserve. Use conservative size estimates or
  representative measurements, not an assumed compression ratio;
- recheck capacity before large writes. If the new artifact cannot fit while
  preserving required recovery points, stop before creating staging or archive
  files rather than pruning usable backups to make room;
- run applicable input-independent source or contract checks before generation;
  keep checks that need the new artifact after generation.

On a failed prerequisite, report the failed phase and stop before the affected
mutation. Keep measured phase durations and capacity observations in a bounded
local receipt. A valid manually produced artifact may still fail unattended
preflight; report artifact validity and scheduled readiness separately.

### Verify backups before applying retention

A backup file is a candidate, not a recovery point, until its contents are
verified. A scheduler can exit successfully while the archive is incomplete,
missing required roots, or unusable by the restore path.

Use an ordered pipeline:

```text
write temporary artifact -> close producer -> test structure -> verify manifest
-> rehearse bounded restore -> promote atomically -> register completed generation
-> prune only older verified generations
```

Keep these invariants:

- partial archives, temporary outputs, and staging workspaces do not count as
  completed generations;
- retention runs only after the newest candidate passes its required checks;
- a failed candidate leaves every prior usable recovery point untouched;
- age-based retention also keeps a minimum floor of verified completed
  generations;
- an interrupted artifact is quarantined or preserved for diagnosis only after
  confirming no live producer still owns it;
- scheduler status, archive existence, and file size are not restore evidence.

This ordering prevents a run that produced an unusable artifact from silently
reducing recovery depth.

### Compare configuration by meaning

Service managers and CLIs may render equivalent set-like values in a different
order. A whole-line string comparison can turn harmless display order into a
false drift alert.

When a watchdog compares effective configuration:

- parse and compare fields independently instead of matching one rendered block;
- normalize whitespace, casing, address notation, or quoting only where the
  configuration contract says those differences are equivalent;
- sort and de-duplicate values only when the field is explicitly unordered;
- keep order-sensitive fields order-sensitive;
- test both directions: reordered equivalent values should pass, while a missing,
  added, or changed value should fail.

Keep the raw observation in the local diagnostic receipt and report the normalized
difference in the alert. This preserves evidence without making presentation order
part of the health contract.

### Compare upstream revisions with verified source

Keep scheduled comparisons useful when upstream moves a file. For example, a
stable release may still use the old path after the development branch moves it.

1. Resolve each branch or release tag to a commit before reading source. Select
   paths separately at each pinned commit. Verify that the selected file contains
   the expected symbol or interface, not just a matching filename.
2. Compare each tracked branch or release channel with its own last verified
   snapshot. Keep that comparison across a layout change instead of resetting
   the baseline. Record the commit and selected paths with the result.
3. If a required fetch fails, a source listing used to resolve a path is
   incomplete, or a required interface cannot be verified, report which revision
   is unverified and preserve its last verified snapshot. Stay quiet only when
   every required comparison succeeds and none finds a relevant change.

Test the old and moved layouts together, a real source change, and an incomplete
read that must leave the baseline untouched. After a repair, check a fresh
receipt from the normal schedule to verify the monitor. Qualify the deployed
runtime separately with its own behavior check.

### Attribute alerts to the failing layer

Preserve the child script's exit status and specific diagnostic before a scheduler
or messaging wrapper summarizes the failure. A script-only job should report its
script or dependency failure; an agent or model failure label belongs only to a
path that actually invoked that layer. When the wrapper cannot classify the cause,
report an unknown scheduled-job failure and point to the bounded source receipt
instead of guessing.

## 3. Resolve helper inputs explicitly

Scheduled agents often run from a project directory, but the instructions they
load may live somewhere else. Before treating a missing file warning as a job
failure, confirm which layer owns the file.

Good rules:

- project files should be opened with repo-relative paths from the job's
  configured workdir;
- installed skill references should be loaded through the skill tooling, or by an
  explicit skill-install path supplied by the operator;
- runtime-generated receipts should go to a known artifact directory, not beside
  the helper script by accident;
- examples in public docs should use placeholders such as `<project-root>` or
  `<skill-name>` instead of machine-specific paths.

If a scheduled run mixes these layers, fix the prompt, script, or skill note so
future runs know where each reference is expected to live.

## 4. Inspect logs with a narrow window

Use the smallest log scope that can answer the question:

```bash
journalctl --user -u <service-name> --since "2 hours ago" --no-pager
```

For file logs, inspect the known file and a bounded line range. Avoid broad
recursive searches across a whole home directory or runtime tree; they are slow,
noisy, and more likely to pull private data into a public report.

Look for:

- missed-run or catch-up messages;
- shutdown or timeout errors near the expected run window;
- partial attempts that did not update the job's normal status field;
- dependency failures that were swallowed by a wrapper script.

### Reconcile missed ticks before rerunning

After a restart or scheduler delay, record the original scheduled time and its
time zone separately from the actual start time of any later attempt. A current
`last_status` or a later `next_run` does not explain what happened to that tick.
Use the scheduler's record for the original time to distinguish these cases:

- **Skipped:** The scheduler explicitly advanced past the occurrence without
  dispatching it. This is a missed tick, not a job failure.
- **Catch-up pending:** The scheduler registered or claimed a late attempt.
  Without start evidence, execution is unconfirmed. If it started but has no
  terminal result, keep its outcome pending or unknown rather than assuming
  success or failure.
- **Outcome unknown:** No matching scheduler decision or execution can be
  verified. Report the evidence gap rather than inferring a skip or failure.

If a catch-up attempt finishes, verify its work and delivery using
[the exact-run checks](#follow-one-run-from-trigger-to-outcome). Record that
result as a late run, not an on-time one. Before triggering a manual rerun,
check whether another attempt is queued or running, and whether it already
published an artifact or sent a notification. Hold the rerun while an attempt
is active or its external effects are uncertain.

## 5. Keep successful runs quiet

For recurring maintenance, make the healthy path produce no output or a compact
single-line receipt. Alert only when action is needed.

A good scheduled helper should:

- exit `0` and print nothing when everything is healthy;
- print a short, actionable message on failure;
- include the next manual command to run when safe;
- keep repair commands separate from detection unless automatic repair is an
  explicit feature.

## 6. Update the existing job before adding another one

When a recurring check needs better behavior, first improve the existing job,
script, or prompt. Add a new scheduled job only when the cadence, destination, or
responsibility is genuinely different.

Before adding a new job, write down:

```text
Purpose:
Cadence:
Owner runner:
Success signal:
Failure signal:
Overlap checked against:
```

This prevents quiet scheduler sprawl and makes future cleanup easier.

## 7. Treat one-shot checks as temporary probes

A one-shot scheduled check can be the right tool for verifying tomorrow's
cleanup, a delayed webhook, or a post-maintenance observation. Keep it different
from recurring maintenance:

- before the scheduled time, record it as `pending`, not failed;
- after the due time, verify the source result instead of trusting only the
  scheduler's status field;
- close, remove, or archive the probe after it has produced its evidence;
- do not convert a one-shot probe into a recurring job unless the responsibility
  really needs a cadence.

This keeps short-lived follow-up checks useful without growing a second layer of
maintenance jobs.

## 8. Verify restarts from outside the process being restarted

A helper launched by a service may inherit that service's process group or
supervisor scope. If it stops or restarts its own parent, the helper may be
terminated at the same boundary. Treat the restart signal as **pending**, not as
proof that the service returned healthy.

For restart-sensitive checks:

- finish and record every pre-restart audit before signalling the service;
- run post-restart verification from an independent supervisor, timer, CI job,
  or fresh process that is not owned by the old service;
- confirm the new process identity or start time, readiness, and one real domain
  query before declaring recovery;
- keep rollback or manual-recovery instructions available if the independent
  verifier never reports back.

This boundary also applies to one-shot probes: a probe that shares the failure
or shutdown scope of its target cannot independently verify that target.

## 9. Close out with evidence

### Separate recovery evidence from incident bookkeeping

Track these outcomes independently so a successful repair does not hide an
unverified scheduled path, and an old alert does not trigger unnecessary repair:

| Layer | Evidence to record | What it does not prove |
|---|---|---|
| Artifact or service | The exact output generation passes its checks, or a fresh domain query succeeds | The unattended runner executed successfully |
| Scheduled execution | A finished execution record and the saved result for that same run | The expected work was performed rather than skipped |
| Notification | The delivery outcome for that run and intended destination, or recorded suppression when silence was expected | A delivered alert proves the underlying work succeeded |
| Incident lifecycle | The incident record was read back after an authorized acknowledgment or resolution | Acknowledgment alone proves recovery |

### Follow one run from trigger to outcome

1. Find the exact execution by run ID, or by job and scheduled time if the runner
   has no run ID. Record whether it was scheduler-triggered or manual. A claim or
   start record without a terminal result shows progress, not success or failure.
2. Read that execution's result. Check whether the job did the expected work,
   skipped it by design, or stopped before completing it. If work was expected,
   match the artifact or domain check to the output generation from that run.
3. Check the delivery outcome for the same execution. For a notification,
   verify the runner's delivery record or the destination receipt. For a quiet
   run, check that the expected suppression was recorded. Keep intentional
   silence, delivery failure, and unknown delivery separate. A saved response
   is not a delivery receipt.

For example, a refresh job can finish quietly because its input has not changed.
Record that as a successful skip; do not attribute an older artifact to that run.
Likewise, a correctly delivered failure alert does not turn a failed refresh
into a successful one.

After a direct repair or manual rerun, report the verified result and keep natural
schedule recovery pending until the existing scheduler triggers a later run and
its expected outcome is verified. Keep historical outcomes intact. Reconcile
missing evidence before repeating work that could publish an artifact or send a
duplicate alert.

If current health checks pass but a historical alert remains open, inspect that
incident's timeline and use the runner's supported acknowledgment or resolution
flow when authorized. Read back the resulting state; do not edit its database
directly or restart a healthy dependency just to clear an alert.

### Verify time-limited inputs at the point of use

Keep reports and services from treating old inputs as current. Track each
input's validity separately from the scheduled run and the incident:

1. Record the exact source version or digest, the evidence that qualifies it,
   and its expiration time with a time zone. A skipped check, closed incident,
   or refreshed output timestamp does not extend the validity window.
2. If the input expires before it is revalidated, have the current report or
   service mark the affected result as stale or unavailable according to its
   contract. Keep unrelated valid inputs and historical snapshots intact.
3. When revalidation succeeds, check the actual downstream file, page, or API
   response. Match it to the newly qualified input before reporting recovery;
   a fresh verification record alone does not prove the consumer adopted it.

For example, an equipment dashboard may still show a cached pass after an
inspection expires. Verify that the live dashboard marks that inspection as
stale at expiration, then confirm that its restored status points to the new
inspection record.

Bind each verification receipt to its artifact or service generation, check
scope, and observation time. A later summary that did not inspect the artifact
is not evidence that an earlier verified result failed. Reuse the receipt while
its relevant inputs remain unchanged; when the generation, configuration, or
check contract changes, rerun the affected checks. Missing evidence is unknown,
not proof of recovery or failure.

A useful closeout note says:

```text
Changed: <script, job, or docs touched>
Scheduler: enabled/disabled, last run, next run
Recovery: <verified generation or query; natural run verified or pending>
Incident: <open, acknowledged, resolved, or not applicable; state read back>
Verification: <commands and short result>
Quiet path: <confirmed or not applicable>
Privacy: <public scan or local-only note>
```

Keep raw logs, account details, and machine-specific paths out of public docs.
