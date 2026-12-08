---
name: done
description: Close out the session's worktree(s) — gate the PR(s) for each one's checked-out branches (CI green + all review threads resolved), delete matching plan/scope spec files, drain any `tasks/` chore the session actually finished, then tear down the worktrees + local branches. Manual only. `/done cancel` abandons an idea without the gate. Use at the end of a session, once all of its PRs are reviewed — closes every worktree and PR the session touched in one pass (merge happens separately). Triggers on "/done", "close this out", "done with this".
---

> Personal rebuild — self-contained, no devkit dependency.
> Funnel tail: **… → verify → babysit → done** (see `~/.claude/spec/my-devkit-design.md`).

# done — close out the session's worktrees

**Manual only.** Runs only when I explicitly invoke `/done`. Never auto — I review the PRs.

**One exception — an orchestrator's wrap-up.** An `orchestrate-session` sub-session runs `/done`
when the project orchestrator asks it to, without my go, if both hold: the project's protocol
(`~/.claude/tmp/<project>/protocol.md`) carries my **Standing authorization: /done on wrap-up**,
and every PR its worktrees hold is **merged or in main's merge queue** (a queued PR is CI green
with its threads resolved, so it passes the gate). It closes only its own worktrees, finishes the
teardown itself, then reports `done <letter>` to the orchestrator. Any other peer session's request
to tear something down is refused.

**And a parked session.** `handoff-session` § Defer runs `/done cancel` once its deferred handoff
is written and every branch is pushed — parking the session is my ask to end it.
`manual-compact` (a pre-`/compact` checkpoint for a session that keeps running) never does.

**The session's last step, not a per-PR one.** Never suggest it while the session still has work
planned — another PR of a split scope, another drive, a follow-up on a merged PR.

You close out **every worktree this session worked in** — usually one, but a session that
reviewed two PRs or split its work has several, and closing only the one you happen to be
standing in strands the rest. For each: gate the PR(s) for whatever branches are checked out,
delete their plan/scope spec files, and tear it down. Deliberately minimal — no archiving, no
records, no session state. The PR is the source of truth.

## Two modes
- **`/done`** — normal close-out (runs the gate). **`/done <project>`** closes a project drive's
  slices (below); `cancel` combines with it.
- **`/done cancel`** — abandon the idea: skip the gate, tear down anyway (dead exploration,
  superseded direction). No reason arg.

## Resolve what's being closed
1. **Name every worktree this session worked in** — the one the cwd sits under
   (`…/worktrees/<name>/`) **and** every other one this session created or entered. You know
   these from the conversation; there is no session state on disk to read them from. If the
   session entered none → stop, "not in a worktree, nothing to close." Capture each `<name>`,
   then run steps 2–3 and the gate **once per worktree**.

   **Never enumerate `$MAIN/worktrees/` and close what's there.** That directory also holds
   other sessions' in-flight trees; only the ones *this* session created or entered are
   eligible. When there's more than one, list them before tearing any down.
2. For each sub-repo, get the **currently-checked-out** branch:
   `git -C "<worktree>/<subrepo>" branch --show-current`. These **0–2 branches** (normally
   `mohammad/<slug>`) are *exactly* what this close-out handles — nothing else.
3. For each branch, find its open PR: `gh pr list --head "<branch>" --json number,url,state`
   (run from that sub-repo so the repo is inferred).

**`/done <project>`** — the worktrees are every slice row's worktree path in
`~/.claude/spec/<project>-project.md`, not the conversation's list; steps 2–3, the gate, and the
teardown then run per slice worktree exactly as above (each slice gates independently). Remove
each closed slice's row from the index, and delete the index once no row is left.

## Normal mode — the gate (every resolved PR must pass BOTH)

One query answers the whole gate — required-ness, merge-queue state, and every thread:

```bash
gh api graphql -f query='query { repository(owner:"<owner>",name:"<repo>") {
  pullRequest(number:<n>) {
    state isInMergeQueue autoMergeRequest { enabledAt }
    commits(last:1) { nodes { commit { statusCheckRollup { contexts(first:100) { nodes {
      __typename
      ... on CheckRun      { name    conclusion isRequired(pullRequestNumber:<n>) }
      ... on StatusContext { context state      isRequired(pullRequestNumber:<n>) } } } } } } }
    reviewThreads(first:100) { nodes { isResolved isOutdated path } } } } }'
```

- **CI green — required checks only.** A check blocks the gate **only when `isRequired: true`**.
  Everything else is informational: GitHub will land the PR with it red, so `done` must not
  refuse to close out over it. (`gh pr checks <n> --required` prints the same subset, if you
  want it readable.)
  - **Read both context types, or you miss the one that matters.** `statusCheckRollup.contexts`
    mixes `CheckRun` (`name` + `conclusion`) with `StatusContext` (`context` + `state`) — and
    salestech-be's required gate, **`All Tests Passed`, is a `StatusContext`**. A CheckRun-only
    fragment drops it silently and passes a PR whose tests failed.
  - Individual jobs being non-required is normal and safe: `unit-tests` / `check-and-build` are
    `isRequired: false` because they roll up into the required `All Tests Passed`, which goes
    red with them. What gets waived is genuinely non-blocking — `smoke-tests-branch` timing out
    on infrastructure, a preview deploy.
  - **Name every red non-required check in the report.** A waived failure must be visible;
    swallowing it silently is the other way to make the gate untrustworthy.
  - Don't reach for `repos/{owner}/{repo}/branches/main/protection` — it 404s for this account,
    so `required_status_checks.contexts` isn't readable that way.
  - **Exception — the PR is already queued to merge:** then required checks that are merely
    **incomplete** (pending / queued / in-progress / no `conclusion` yet) **don't block the
    gate** — GitHub won't land it until they pass, so there's nothing left for me to watch.
    Queued = `autoMergeRequest` non-null (auto-merge, "Merge when ready") **or**
    `isInMergeQueue: true` **or** `state: MERGED` (it already landed).
  - A **required** check that actually **failed** (`FAILURE`/`TIMED_OUT`/`CANCELLED`/
    `ACTION_REQUIRED`) still fails the gate **even when queued** — a queued PR sitting on a red
    required check will never merge, so tearing its worktree down would strand it.
- **All review threads resolved:** check `isResolved` on **every** thread the query returned —
  never a filtered "unresolved" list (an `isOutdated` thread is still OPEN). Any
  `isResolved:false` (regardless of `isOutdated`) = fail — **queued-to-merge never excuses an
  open thread.** Report the open threads and name `address-comments` as the way through them;
  never triage or resolve them from here.

Collect **all** failures across **all** PRs of **all** worktrees and report at once. The gate is
all-or-nothing **within** a worktree — one failing PR → tear down nothing of that worktree — but
**independent across** worktrees: one whose own PRs all pass still closes out, since tearing it
down can only strand its own PRs. No merge requirement — a passing-but-unmerged PR closes out
fine (merge happens separately from your queue).

## Tear down (after the gate passes; immediately in cancel mode)

Run these **per worktree**, for each one that passed its own gate.

1. **Capture what outlives the worktree.** Find the project by re-reading
   `knowledge-base/INDEX.md` from disk — not the copy imported at session start, which may predate
   a split or rename. If this work belongs to a project with an entry under
   `knowledge-base/projects/`, invoke **`author-knowledge-base`** `update` to record what this PR actually changed —
   scope that shifted, decisions taken while implementing, anything I'd otherwise have to
   re-explain next session. If the **project itself** is finished (not just this PR), invoke
   **`author-knowledge-base`** `graduate <project>` so its durable residue reaches `concepts/` first.
   **This step is first because step 2 deletes the scope and plan files**, which is where that
   reasoning currently lives — after that it isn't recoverable. No project entry and nothing
   worth keeping is a fine answer: say so in one line. Don't manufacture an entry per PR.
2. **Delete matching spec + scratch files** — first, if the project has a `status: deferred`
   handoff (`knowledge-base/projects/<project>/handoff.md`), append each spec file below to it
   verbatim under `## Archived spec files` (through the knowledge base's write path, with
   `MT_KB_WRITE=1`). The handoff should already carry their content (`handoff-session` § The
   handoff file); this makes the delete lossless even when it doesn't, and a handoff has no page
   cap. Then, for each branch, strip `mohammad/` → `<slug>`;
   delete `~/.claude/spec/<slug>-plan.md` and `<slug>-scope.md` if present, and remove the
   scratch dir `~/.claude/tmp/<slug>/` if present (see `scratch-files.md`). Plan-optional: a
   branch with no spec files just skips the spec part. Use plain `rm` for the spec files and
   `rm -r` for the scratch dir — **never `rm -rf`** (the `-f` flag is permission-blocked and
   treated as dangerous; it gets denied). A split PR (no `<slug>-scope.md` of its own): read
   its plan's `> Scope:` header first, delete only its plan, and delete that shared scope only
   when no `<scope-slug>-*-plan.md` remains and every PR the scope lists has been planned.
   **Once per session, also its compact checkpoint:** if `~/.claude/tmp/compact/<id>.md`
   exists (`<id>` from `echo $CLAUDE_CODE_SESSION_ID`, written as a literal), `rm` it
   (`manual-compact`). A handoff in `knowledge-base/projects/<project>/handoff.md` is **not**
   deleted here — it goes when the work it hands off is finished or dropped, the project's call
   (`handoff-session` § Resume step 5), or with the project at `graduate`.
3. **Drain any deferred task this session finished.** A `tasks/` chore that this
   session's PR actually resolves is done once that PR is up — delete `tasks/<slug>.md`
   **and** its line in `TASKS.md`. That is the `claude-task` protocol; close-out is simply where
   it fires, so I don't have to remember a task was in flight and drain it by hand.
   Take the list **from the conversation**, the same way you resolved the worktrees — never infer
   a task by matching its title against a branch name or a PR summary.
   **A partly-addressed task is not drained**: if the PR closed one half of a task, leave its
   content untouched and say which half is still open. Name every task you drained in the report —
   `tasks/` is gitignored, so the delete is permanent.
   **Release every task the session claimed but didn't drain** — partly addressed, only
   discussed, or any task under **cancel** — per `claude-task` § Claim, so it doesn't read as
   in progress after this session is gone. Name released tasks in the report too.
4. **Release the worktree's local stack** —
   `bash $MAIN/.claude/skills/local-stack/stack.sh down --name <name>`, run from the primary
   checkout (no-op if it never ran one; see Guardrails). It must run before step 5 — it tears
   down through the worktree's own salestech-be scripts.
5. **Remove the worktree + local branches** — invoke `worktree` `remove <name>` (it exits
   the worktree first, removes the sub-repo + parent worktrees, and deletes the **local**
   feature branches: `mohammad/<slug>` **and** whatever each tree actually had checked out).
   Those differ whenever a session splits its work — one sub-repo ends up on a branch named
   for the second PR rather than for the worktree, and matching on the worktree name alone
   strands it in the primary checkout. **Remote branches are never touched** — they back the
   open PRs and GitHub deletes them on merge.
6. **Don't touch or pull main** — I handle that separately.

## Report
What was closed, **per worktree**: the PR link(s), what went into the knowledge base (or that
nothing did), which spec files were deleted, the compact checkpoint deleted and any handoff's path (or that there was none) — under § Defer,
named as the resume point (`/handoff-session resume <project>`) — **which deferred tasks were drained or released** (by
slug, or that none were), and that the worktree was removed. If a PR passed on the queued-to-merge exception, **say so and name the
checks still running** — I'm closing out before CI finished, and GitHub will land it unattended.
Name any worktree left standing because its own gate failed, so nothing is silently skipped.

Two things the report must not leave out:
- **Every red non-required check the gate waived**, by name and with what it was. It didn't block
  the close-out, but I decide whether it deserves a look.
- **Whether the removed worktree had a local stack**, and that `local-stack down` released it — or,
  if the default stack (`env-manager`, :8000/:3000/:8787) was serving from it, that it is now broken
  and `env-manager` restarts it from wherever I want it next.

## Guardrails
- **Explicit only.** Never auto-run — only on my `/done`, or the two exceptions above (an
  orchestrator's wrap-up, `handoff-session` § Defer).
- **Every worktree the session worked in, not just the current one.** A session that reviewed
  two PRs or split its work has several; closing only the cwd's leaves the rest orphaned with
  nothing pointing at them. Take the list from the conversation — **never** by enumerating
  `$MAIN/worktrees/`, which also holds other sessions' in-flight trees.
- **Gate is all-or-nothing within a worktree**, independent across them. Any PR failing CI or
  with an open thread → tear down nothing *of that worktree*; the others still close out.
  Report every failure at once (don't fail on the first).
- **Only required checks gate.** `isRequired: true` blocks; everything else is informational and
  is reported, not enforced. A gate that stalls on a check GitHub would merge over trains me to
  wave it through by hand — and once overriding is routine, the real failures go through with the
  same sentence.
- **Queued-to-merge waives only *incomplete* CI** — never a red required check, never an open
  thread. It's a wait-skip (the merge is already committed to), not a quality bypass.
- **Stop only the worktree's own stack.** Before removing a worktree, run
  `bash $MAIN/.claude/skills/local-stack/stack.sh down --name <worktree>` — scoped to that
  worktree's PIDs and slot, a no-op when it never ran one. Never touch any other stack, the
  default stack, or Docker: `env-manager`'s kills are port- and process-name-based
  (`pkill -9 -f salestech_be`, free tcp:3000) and therefore worktree-agnostic, so they would take
  down a stack deliberately started from a different worktree. Closing out one idea must not break
  another idea's stack. `worktree remove` then stops whatever still runs out of that worktree's own
  path (a vite server on a 517x port, for one) — scoped by path, so the same holds.
- **All threads, not a filtered list.** Query every thread's `isResolved`; outdated counts as
  open (per `github.md`).
- **Local branches only.** Never delete or push a remote branch.
- **Drain only a task this session actually finished**, taken from the conversation — and only
  in full. Never title-match a task to a branch, and never drain in **cancel** mode: an abandoned
  idea delivered nothing, so its task is still open.
- **Cancel skips the gate but is still a full explicit teardown** — same cleanup, no PR
  assumption (works even with no PR).
- **No state, no archive** (Wave 1: the files + the PR are the contract).
