---
name: babysit
description: Watch CI checks + PR review threads for the current worktree's PR(s) — or, given a project name, every slice PR in that project's index — in a poll loop, paced to a ~25-minute CI run (~10-minute polls, so review comments are still picked up promptly), and exits by announcing "ready for your review" with the PR link once required checks are green and every thread is resolved — or "not approvable yet" when a review gate CI doesn't show (the builder agent's no-approval decision, a failed PR-description validation, which it rewrites itself unless the section waits on my screenshots) is still unmet. Auto-starts as the funnel tail right after verify opens the PR; standalone it runs on my explicit invoke. Reports failing checks (trimmed logs) and runs update-branch on a conflicted or stale branch; reruns a genuinely-flaky failure once and an infrastructure failure (rate limit, status post, lost runner) without asking, and goes loud + stops once the same check has failed across two pushes. Unresolved review threads are handed straight to address-comments, which carries its own gate. Use --watch-only for a single-shot check. Triggers on "/babysit", "babysit the PR", "watch CI".
argument-hint: [<project>] [--watch-only]
allowed-tools:
  - Bash
  - Read
  - ScheduleWakeup
  - Skill
  - ToolSearch
  - PushNotification
---

> Personal rebuild — self-contained, no devkit dependency.
> Funnel tail: **… → verify → babysit → done** (see `~/.claude/spec/my-devkit-design.md`).
> Self-contained — no scripts, no devkit plugin; all inline `gh`.

# babysit — watch CI + PR comments

**Two ways in, and only two.** `workflow` runs me automatically once `verify` has opened the PR —
that's the funnel tail, no approval needed. Outside a drive, I run when I'm explicitly invoked.
What I still never do is **nudge after a push** (the deliberate difference from devkit's): no
un-asked-for poll loop attaches itself to an ordinary `git push`.

Each invocation is **one poll iteration**: check, report, schedule the next.

**The loop carries the PR to reviewable, then hands it to me.** My own review starts at the
"ready for your review" announcement, not before — so "babysit it, I'll review when it's ready"
needs no extra instruction; it is what the loop already does.

## Resolve the PR(s) (first iteration)

The current branch is `mohammad/<slug>` in one or both sub-repos. For each sub-repo whose
checked-out branch matches the current branch (`git -C <subrepo> branch --show-current`), find
its PR — so a cross-repo idea (backend + frontend) is watched as one set:
- repo: `gh repo view --json nameWithOwner` (run in that sub-repo)
- PR: `gh pr list --head "<branch>" --json number,url,state`

**`babysit <project>`** — watch every slice PR the project index
(`~/.claude/spec/<project>-project.md`) lists, not the current worktree's: each row's PR link
gives repo + number, and each row's worktree path is where its git commands run
(`git -C <wt>/<repo>`). The rest of this skill applies per PR, as for a cross-repo idea. When a
slice's PR is seen merged, set its row to `merged`; that index is the only file babysit writes.

No PR anywhere yet → report "no PR for `<branch>` yet — nothing to watch" and stop (don't loop).
No CI run yet → **check mergeability before assuming "too early"** (see the *Check* block).
Not conflicted → `ScheduleWakeup(120s)` and return (skip in `--watch-only`).

## Each iteration (per PR)

**Check** (in parallel across the PRs):
- CI: `gh pr checks <n>` + `gh run view <run-id> --json
  jobs,status,conclusion,startedAt` for per-job status/conclusion **and the run's age**, which
  is what picks the next poll interval (see *Poll cadence*). Elapsed = `date -u +%s` minus
  `startedAt`.
  - **Which of those actually block the merge: `gh pr checks <n> --required`.** Plain
    `gh pr checks` has no blocking column — it lists everything flat, so a red informational
    check reads exactly like a red required one. Run both and treat the `--required` set as what
    matters: a failure in it is actionable, a failure outside it is reported as non-blocking and
    never triggers the go-loud rule below. On salestech-be the required set is two entries
    (`All Tests Passed`, `Frontend Breaking Changes Check`) — `All Tests Passed` is the
    aggregator the individual test jobs roll up into, so a real test failure still surfaces.
  - **salestech-be's description verdict: never read it from `gh pr checks`.**
    `validate-description` runs only when the body changes and is *skipped* on every push, so
    after any push the head commit shows `skipping` and a failing description looks clean. The
    verdict is the latest **non-skipped** run of the workflow on the PR's branch:
    `gh api "repos/ReevoAI/salestech-be/actions/workflows/pr-description-validation.yml/runs?branch=<headRefName>&per_page=20" --jq '[.workflow_runs[]|select(.conclusion!="skipped")][0].conclusion'`.
    On `failure`, the failed sections are the `**❌` lines of the latest comment containing
    `<!-- pr-description-validation -->` (the bot edits that comment in place but never marks
    a pass, so read it only after the run says `failure`).
- **Review gates — what withholds approval without a red check.** On salestech-be and
  frontend-monorepo, two gates are unmet until they pass. Neither ever shows up in
  `gh pr checks --required`:
  - **The builder agent's decision.** Passed when `eng-automation-user` has an `APPROVED`
    review. Otherwise read the latest `reevo-builder-agent-code-review[bot]` review and the line
    under its `## Decision` (`gh api repos/<owner>/<repo>/pulls/<n>/reviews`). A review whose
    `commit_id` isn't the head SHA is stale: one is coming for the new push, so wait for it. Once
    the required checks are done, wait at most 30 minutes more, then report it as pending and
    stop waiting. What clears each decision:

    | Decision | Clears when |
    |---|---|
    | `No approval (receipt): visual_verification` | screenshots of the pinned head are in the body (`pr-screenshots`; mine to attach if verify couldn't). When it says the media **predates the head** (typically after update-branch), re-capture the surface it names at the new head with `pr-screenshots`, swap only that image in the live body, then post the re-review comment |
    | `No approval (receipt): policy_other` | the named policy point is satisfied; new evidence alone won't flip it |
    | `Block: N open blockers` | its blocker threads are fixed — they reach `address-comments` as threads |

    It re-reviews on commits, not on body edits
    (`knowledge-base/concepts/github/builder-agent-review-triggers.md`). So whenever the body
    gains evidence after its latest review without a commit — verify's results, screenshots, a
    rewritten Verification section — post a top-level `gh pr comment` asking `@reevo-builder-agent`
    to re-review, naming what changed in one line ("Verification now has an in-app pass with the
    picker screenshot at `<sha>`"). Post it once per evidence change — track the head SHA and what
    was added — never as a repeat ping on the same evidence.
  - **The description verdict** above. `failure` is an unmet gate — rewrite what it names
    (*A failed description*), don't ask.
- **Mergeability — why a run may not exist at all.** `gh pr view <n> --json
  mergeable,mergeStateStatus`. `CONFLICTING` → the PR is dirty, and **a conflicted PR gets no CI
  runs scheduled at all** — so an absent run means dirty far more often than it means too early.
  Run update-branch without asking (see *Update-branch*). Only a conflict handed back to me leaves
  the PR on the 600s comment-watch cadence: no run is coming until I resolve it. `UNKNOWN` → GitHub is still computing it; re-poll
  normally and don't report anything.
- **Staleness.** Age of the merge-base with the PR's base:
  `git log -1 --format=%ct $(git merge-base origin/main HEAD)`. Older than **3 days** →
  run update-branch (see *Update-branch*) and say so in the report. Read the base branch first
  (`gh pr view <n> --json baseRefName`) — on a PR **stacked** on another feature branch,
  update-branch merges **that parent**, never `main` (`git-merge.md`), and the merge-base to
  measure is against the parent.
- **Parent merged.** On a PR stacked on another feature branch, check every poll whether the
  parent's PR has merged (`gh pr view <baseRefName> --json state,mergedAt`). Once it has → run
  update-branch for the parent-merged case (`git-merge.md`: the parent, skipped if deleted, then
  `origin/main`), push, retarget to `main` if GitHub hasn't (`gh pr edit <n> --base main`), and
  say so in the report. This is what carries a PR built on an unmerged dependency
  (`workflow` § 1) onto `main`.
- **PR threads — ALL of them, incl. outdated.** Query every thread and read `isResolved`
  directly (an `isOutdated` thread is still OPEN — never trust a filtered "unresolved" list,
  per `github.md`):
  ```bash
  gh api graphql -f query='query { repository(owner:"<owner>",name:"<repo>") {
    pullRequest(number:<n>) { reviewThreads(first:100) {
      nodes { isResolved isOutdated path line comments(first:1){nodes{body}} } } } } }'
  ```
  Any `isResolved:false` = unresolved.

**Update-branch — run it, never ask.** In the PR's worktree (`git -C <wt>/<repo>`), per
`git-merge.md` (stacked PRs included): fetch, merge the base, resolve the conflicts, commit the
merge, push, and treat the new run as fresh (the *< 20 min* cadence row). A generated file —
`openapi.json`, `schema.sql` — is regenerated, never resolved by taking a side. Stop and hand back
only when a conflict needs a judgment between two intents (both sides changed the same logic):
`git merge --abort`, list the files, and keep watching on the 600s row. Babysit never merges the
PR itself.

**A stacked layer dropped from the merge queue — re-merge it, never ask.** Queued with its parent,
a layer can land with it in one pass. When the parent lands alone, GitHub retargets the layer to
`main` and re-checks it as a plain merge. The layer still carries the parent's original commits,
so wherever it edits lines the parent introduced, that conflicts. The queue drops the layer
(`RemovedFromMergeQueueEvent` reason `merge_conflict`, the second the parent merges) and every
layer above it (`stack_invalidated`). In the layer's worktree, `git fetch origin`, then
`python3 .claude/skills/babysit/stack_squash.py remerge <parent's final head>` (from the
mt-devkit checkout; the head is `gh pr view <parent> --json headRefOid`). It merges
`origin/main` and resolves each conflict three-way against that head, which is exact, not a
judgment between two intents. Push. Anything it leaves follows the hand-back rule above. Layers
above it update-branch per `git-merge.md`. Report which layers dropped and that they're pushed,
ready to re-queue.

**A queued PR shows `UNMERGEABLE` — an update-branch chore, not a state.** When
`mergeQueueEntry.state` is `UNMERGEABLE` while `main` merges cleanly, a PR ahead in the queue
conflicts with it. Find which (`git merge-tree` against each head ahead), report it, and ask me
to dequeue — I do that myself. Once that PR merges, update-branch (re-bake or regenerate, never
take a side), push, and report it ready to re-enqueue; a stack bottom-up. Recipe:
`knowledge-base/concepts/release/merge-and-deploy.md`.

**A failed description — rewrite it, never ask.** On a `failure` verdict, sort each `**❌` line:
- **Waiting on me** — missing visual media (the Visual Verification placeholder, screenshots) or
  in-app results still pending in `## Verification`. Report it; `pr-screenshots` covers the media
  when verify's in-app strategy applies.
- **Everything else is prose the harness wrote** — a Summary shape, a missing Before/After table
  or `## Known gaps`, a `## Verification Metrics` line. Rewrite it now:
  1. Read the live body (`gh pr view <n> --json body -q .body`), never a local draft.
  2. Edit only the failing sections, per the repo's convention (`pr-description` routes it).
     Every other line — every attachment line above all — stays byte-for-byte (`github.md`).
  3. Preflight (`python3 <repo>/scripts/hooks/validate_pr_description.py --body-file <file>`),
     then `gh pr edit <n> --body-file <file>`. The edit re-runs `validate-description`; read its
     verdict next poll.

A body edit that adds no evidence needs no builder-agent re-review comment (*Review gates*). The
same section failing again after a rewrite goes loud, like two failed pushes.

**Don't wait on the re-run after a base merge.** On a PR whose base is not `main`, when the PR was
green and update-branch's merge is its only new commit: run the tests covering the conflicted
files locally (`local-test-scope.md`), push, and announce ready on the prior green run, noting the
re-run as non-blocking. A red that then appears and touches the PR's own diff is still the PR's to
fix.

**On a failed CI job** — surface just the failure, not the whole log:
`gh run view <run-id> --log-failed` (already only the failed steps); if still long, `grep`/`tail`
around the `##[error]` marker.

**Flaky rerun — at most once, only when it's not ours:** compare the failing test's file paths
against `git diff origin/<base>...HEAD --name-only` (`<base>` = the PR's `baseRefName`). If **no overlap** (the failure doesn't touch anything
you changed) **and** this `headSha` hasn't been rerun yet → `gh run rerun <run-id> --failed`
**once**. If it fails again, or the failing paths overlap your diff → report it as actionable.
Track rerun state per `headSha` (a new push resets it).

**An infrastructure failure — rerun it, never ask.** When the failed log shows the job died on
infrastructure rather than code, babysit owns the rerun, the way it owns a failed description.
The signatures:
- `API rate limit exceeded for installation`: the CI GitHub App's org-wide limit.
- A status-post step failing after the job computed a success verdict, e.g. "Report test
  results" logging `Posting All Tests Passed=success failed`.
- A lost runner, or a job cancelled by infrastructure ("The runner has received a shutdown
  signal", "lost communication with the server").

`gh run rerun <run-id> --failed`. For a rate limit, wait first: the installation limit is
hourly, so an immediate rerun hits the same wall. Schedule the rerun on a 3600s
`ScheduleWakeup` and say so. Infra reruns don't use the flaky rerun's one-shot budget, and like
every rerun they aren't attempts. Ceiling: after **3** infra reruns on one `headSha`, stop
rerunning and report it as an outage. A failure that matches no signature, or whose log also
shows a test or build error, is not infrastructure.

**Base-inherited red — not this PR's to fix.** On a PR whose base is not `main` (stacked on
a slice, a long-lived split base), a failing required check is **base-inherited** when its failing
paths don't overlap the PR's diff (`git diff origin/<base>...HEAD --name-only`) **and** its cause
is outside this PR, either:
- **on `main` but not yet in the base** — `git log origin/<base>..origin/main -- <failing paths>`
  shows it, or (for `Frontend Breaking Changes Check` and similar contract checks) it fails on
  routes or types `main` added that the base lacks. It clears once the base takes `main`; or
- **already in the base** — the PR it stacks on carries it:
  `git log origin/main..origin/<base> -- <failing paths>` names the commit. It is fixed in that
  PR, and reaches this one at the next update-branch.

Either way the fix isn't this PR's, and the merges that clear it are mine. So: report it **once**
as "base-inherited", naming the commit behind it and which of the two it is; no rerun; never fix
it in this PR; it never counts toward the go-loud rule below and never holds the ready
announcement. Never merge `main` into the PR or the base to clear it. A red you can't place on a
commit this way is not base-inherited — handle it as usual.

**Same check failing across two pushes → go loud and stop.** Track failing check names per
`headSha`. Once the same check has failed on **two distinct head SHAs** — a fix was pushed and it
failed again — drop the quiet mode: print the full `--log-failed` output, say plainly that two
attempts haven't fixed it, and **stop the loop** (no `ScheduleWakeup`). A loud report that quietly
re-polls ten minutes later is exactly the failure this exists to prevent. Reruns are not attempts;
only a new `headSha` is.

**Report** (concise — don't fix, don't dispatch):
- A small status table: PR / workflow / job / status·conclusion. Mark which rows are required;
  a red non-required check is worth one line saying it's not blocking, not an investigation.
- Unresolved threads: `path:line` + the comment body.
- Surface what's failing; **I** (or the orchestrator) decide how to fix. Track already-reported
  run IDs + thread IDs so you don't re-report the same thing every loop.
- **Threads are handed off, never triaged here** — `address-comments` owns the verification, the
  tiering and the gate. Print them, then hand over (see *Finish the iteration*). Don't work out
  what you'd do about them and don't summarize it; that is the handoff's job, done properly.

## Poll cadence

**A full CI run takes about 25 minutes.** Polling every 90s against that just burns ~16 wasted
checks watching a run that was never going to be finished. So the cadence is driven by *what
we're actually waiting on*, and the **10-minute base interval exists for review comments** —
those can land at any moment, and they're the reason we don't simply sleep for 25 minutes.

| Where things stand | Next wakeup |
|---|---|
| PR exists, no CI run registered yet | **120s** — only waiting for the run to appear |
| PR is `CONFLICTING` and the conflict is handed to me — no run will ever be scheduled | **600s** — only comments to watch until I resolve it |
| CI in flight, run age **< 20 min** | **600s** — CI won't be done; this poll is for new review comments |
| CI in flight, run age **≥ 20 min** | **300s** — inside the expected finish window, tighten up to catch the result |
| CI finished; only unresolved threads left | **600s** — nothing but comments to watch |
| CI finished; the builder agent hasn't reviewed the head yet | **600s** — up to its 30-minute wait |
| A rerun was just triggered | treat as a fresh run — back to the **< 20 min** row |

Take the **shortest** interval across the PRs being watched (a cross-repo idea polls on whichever
repo needs attention soonest). Never go below 120s, and **never above 600s** — ten minutes is the
longest I'm willing to go without noticing a new review comment.

**25 minutes is the expected duration, not a deadline.** Don't report a run as slow, stuck, or
hung while it's inside that window — it's simply still going. Only call it out once it's well
past (~40 min+), and even then as an observation, not a failure.

## Finish the iteration

- **`--watch-only`** → print the status table + unresolved threads, then exit. No wakeup, no loop.
- **Loop mode (default)** → every PR's `--required` checks passed (a base-inherited red counts
  as passed, and so does the prior green run while a base merge's re-run is still going)
  **and** zero unresolved threads **and** no builder-agent review still awaited for the head (within
  its 30-minute wait)
  → **ready for your review**: announce it and exit (do **not** invoke or suggest done — `/done` ends the
  whole session, not one PR — and do **not** write any state beyond marking the PR ready for
  review in the session's todo list, per `todo-list`). The announcement:
  - leads with **"Ready for your review"** and each PR's link, one line per PR (links every time,
    per `github.md`) — or, when any review gate (above) is unmet, with **"Not approvable yet"**
    instead. A green PR the reviewer won't approve is not ready, and saying so is the point;
  - under the links, one line per unmet gate: the builder agent's receipt reason and what
    clears it (table above), and each failed description section. A section waiting on me —
    screenshots, pending in-app results — is named as mine; every other one is already
    rewritten (*A failed description*), so name what was rewritten and that its verdict is
    re-running. Plus any re-review comment posted;
  - lists any other non-required check that failed or is still running, one line each, marked
    non-blocking. These never hold the announcement back;
  - for a stack, names each layer `stack_squash.py predict origin/main <bottom-head> …
    <top-head>` marks `AT RISK`: queued together it can land in one pass, but if its parent
    lands without it the queue drops it (re-merged per *A stacked layer dropped*);
  - lists each base-inherited red, one line each with the commit behind it, marked
    non-blocking — and, after a base merge on a green PR, the CI re-run still going;
  - is also sent as a `PushNotification` (load it via `ToolSearch` if deferred) — "PR ready for
    your review" (or "PR not approvable yet: <gate>") + the link — since this is the moment I'm
    most likely away from the session.

  The loop's **only other exit** is the two-failed-pushes escalation above — that one hands back
  instead of scheduling. Otherwise
  schedule the next poll at the *Poll cadence* interval:
  `ScheduleWakeup(delaySeconds: <from the table>, reason: "<what we're waiting on — e.g. 'CI ~14 min in of ~25; checking for review comments'>", prompt: "Continue babysit — run one more poll iteration for the current worktree's PR(s).")`
  — for a project, the prompt is "Continue babysit <project> — run one more poll iteration for
  every slice PR in its index."
- **Keep the loop quiet when nothing changed.** At a 10-minute cadence most iterations have no
  news. If no check changed state and no new thread appeared, emit **one line** ("CI still
  running, ~14/25 min, no new comments") — not a repeat of the full status table.
- **Unresolved threads → hand off to `address-comments`.** Schedule the wakeup **first**, then
  invoke the skill in the same turn. Ordering is the whole design: the loop is already armed, so
  CI keeps being watched through however long the triage conversation runs. babysit owns the
  resume, and `address-comments` needs to know nothing about the loop.

  This is a handoff, not auto-fixing. `address-comments` reads every thread, triages it into a
  numbered report, finalizes, and waits for my explicit go before it touches code or replies to
  anything — except when every comment verifies as Implement, where it says so and executes from
  the report, since there is nothing for me to decide (or when the PR's branch resolves to
  agentic, per `workflow` § Modes). What goes away is my having to say "yes,
  go look at them" — the same friction the `verify → babysit` pause had, where the only thing
  the pause ever produced was a delay.

  The handoff turn only ever reads, unless the report comes out all-Implement: `address-comments`
  verifies threads with `gh` and stops at the report, so nothing it does in that turn needs more
  than this loop already carries.

  **Hand off once per set of threads, not once per poll.** Track handed-off thread IDs the way
  you already track reported run IDs. Threads still open next iteration are already in the report
  I'm holding, and re-invoking on them restarts a triage I'm in the middle of. Only genuinely new
  threads trigger another handoff.

## Guardrails

- **Two entry points: the funnel tail, or my explicit invoke.** `workflow` starts me right after
  `verify` opens the PR. Never attach to a bare `git push` outside a drive, and never nudge.
- **Pace to the cadence table — a 90s poll is a bug.** CI takes ~25 min; the 10-minute base
  interval is there to catch review comments, not to hover over the run.
- **All threads, not a filtered list.** Outdated counts as open (`github.md`).
- **Flaky rerun is one-shot per headSha,** and only when the failure doesn't overlap your diff.
  After that, report it — never rerun endlessly to force green. An infrastructure failure (rate
  limit, status post, lost runner) is rerun without asking, outside that budget, up to 3 times
  per headSha.
- **A missing CI run is a symptom, not a state.** Check `mergeStateStatus` before calling it
  "too early" — a conflicted PR never gets a run, so the 120s wait would loop forever.
- **Two failed pushes on the same check ends the loop.** Go loud and hand back; don't keep
  polling something that needs me. A base-inherited red is exempt — it is the base's, not a
  failed attempt.
- **Report, don't fix — that rule is about CI.** Surface a failing check and let me decide the
  fix; never dispatch a fix agent, never close out. Review threads are the single exception:
  they go to `address-comments`, which gates them itself. Update-branch is the other: babysit
  runs it itself (see *Update-branch*). So is a failed description, below.
- **A `validate-description` failure is fixed, not reported** — the one CI failure babysit owns.
  Only a section waiting on my media or results stays report-only. The rewrite is a surgical edit
  of the live body, so what I attached survives (`github.md`).
- **Review gates are read, never worked around.** Post the `@reevo-builder-agent` re-review
  comment yourself (a request to the bot, not review feedback — so top-level, not inline), and
  never announce "Ready for your review" over an unmet gate.
- **Poll inline, in main orchestration — never delegate the watch.** babysit is a main-loop
  task: one inline `gh` check + `ScheduleWakeup`, nothing more. Never dispatch a subagent to
  poll CI/threads, and never arm a persistent `Monitor` to watch — a delegated watcher lingers
  as a background task and silently duplicates the loop. Subagents are one-shot (bounded task →
  report → end); watching over time is the orchestrator's job, here in the main chat. This also
  means: don't bundle "report CI status over time" into an implement/verify subagent's prompt —
  that's what makes it arm a lingering monitor.
- **No state, no auto-transition.** Reaching green doesn't trigger done — closing out is my
  explicit `/done`.
