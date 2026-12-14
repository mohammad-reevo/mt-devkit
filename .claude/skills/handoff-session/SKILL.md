---
name: handoff-session
description: Write a session's working state into the knowledge base as one rich, disposable handoff — `knowledge-base/projects/<project>/handoff.md` — so nothing is lost if the session, its worktree, or `~/.claude/tmp` goes away. It retains a LOT — the question, every id / link / query / verified fact with its source, decisions with their reasons, mid-session corrections, file:line touchpoints, the rules I set (verbatim), progress, every ticket and PR (merged and closed too) with its branch, head SHA and reopen recipe, the environment and its restart recipe, loose ends, what's blocked on me, and the ordered next steps — and folds in the session's scope, plan and scratch files. Every state is dated, and resume re-checks all of it live before acting. Its default, `defer`, parks the session so a fresh one can pick it up later cold, then closes it out — branches pushed, open PRs closed (branches kept, reopen recipe recorded), its started Linear tickets moved back to Todo, `/done cancel`; `list` shows handoffs, `resume <fuzzy>` reads one back in and picks up at its next step. Not a pre-`/compact` checkpoint for a session that keeps running (that's `manual-compact`), and not a tooling chore (that's `claude-task`). Triggers on "write a handoff", "handoff this session", "defer this session", "park this", "save this session for later", "resume the <x> session", "/handoff-session".
---

# handoff-session — park a session, and resume it cold later

A session holds context no file does: what was researched, what the user pushed back on, the
rules they set, what got agreed, where it stopped. Closing the session throws all of it away.
This skill writes it down and closes the session out, so a new session with zero context —
days or weeks later — continues as if nothing happened.

Not for a session that keeps running and is about to `/compact` — that's `manual-compact`, a
session-scoped checkpoint that tears nothing down.

Not `claude-task` (a harness chore to do later). It is a `knowledge-base/projects/` entry, but an
unusual one: **one conversation's working state**, deliberately exhaustive and disposable, sitting
next to the project's curated entries rather than replacing them.

## Router

- **`defer`** (default — "write a handoff", "park this", "save this session for later") →
  **§ Defer**. The session ends, and is closed out.
- **`list`** → **§ List**.
- **`resume <fuzzy>`** ("pick up the skills-in-workflows session") → **§ Resume**.

## Store

- `knowledge-base/projects/<project>/handoff.md` — the parked session's handoff.

**The unit is the project.** `<project>` is the `projects/` entry the session's work belongs to
(re-read `knowledge-base/INDEX.md` from disk to find it). A session that belongs to no project —
a one-PR fix, a standalone investigation — becomes its own small project: `projects/<slug>/`
with just the handoff in it. One handoff per project; a second session on the same project
updates it in place.

The knowledge base, not `~/.claude/tmp/`, because a handoff exists so work can resume cold:
scratch can be lost, and it sits outside where project context is actually looked for.

### Writing it

`knowledge-base/` is the store `author-knowledge-base` owns, so its write rules hold:

- **Through Bash, never `Edit`/`Write`**, with the `MT_KB_WRITE=1` marker — the store is
  symlinked to the primary checkout and the guards refuse a tool write. `projects/` writes skip
  the yes: write first, then show what was written.
  ```
  MT_KB_WRITE=1 cat > knowledge-base/projects/<project>/handoff.md <<'KB_EOF'
  <the handoff>
  KB_EOF
  ```
- **A single-file project becomes a folder first:** `projects/<project>.md` →
  `projects/<project>/overview.md` (a plain `mv` with the marker — the store is gitignored),
  fixing its index line's link.
- **Index line:** add one under `## Projects` in `INDEX.md` for a new handoff —
  `- [<Project> handoff](projects/<project>/handoff.md) — disposable session dump to resume
  from: <the ids, error strings, and terms a resuming session will have on screen>`. Refresh it
  when the handoff's subject moves.
- **The one-page cap does not apply.** A handoff is marked disposable and exempt; thin is its
  failure mode, not length.

---

## The handoff file

### 1. Rebuild from the conversation — don't re-research
Everything goes in from what the session already established. No new subagents, queries, or
reads just to fill the file. A fact the session never checked goes under **Caveats** as
unverified; it doesn't get looked up now.

**Fold in the session's scratch and spec files — their content, never a path.** Nothing in the
handoff may depend on a file `/done` deletes:
- `~/.claude/tmp/<slug>/` — implementation notes, query outputs, drafts.
- `~/.claude/tmp/compact/<session id>.md` — the `manual-compact` checkpoint, if the session
  wrote one. After a compaction it holds what the conversation no longer does.
- `~/.claude/spec/<slug>-scope.md` — the goal, the cause and difficulty, **every approach
  considered, rejected ones included with why** (a resuming session otherwise re-proposes them),
  the decisions, and the open questions with their answers.
- `~/.claude/spec/<slug>-plan.md` — each task with its status, the research verdicts behind the
  breakdown (what was checked and what it showed), the exact rule text the change implements,
  plan amendments, and the `## Declined review findings` with reasons.

A summary of a spec file is where the loss happens ("everything load-bearing is copied above",
and then the rejected approaches weren't). When in doubt, copy the section.

### 2. Retain a lot
The handoff's job is to make re-deriving unnecessary, so the bar is "would the reader have to go
find this again?" — if yes, it goes in. In particular:

- **Every identifier:** record ids, org / user ids, PR / ticket / Slack-thread links, flow ids,
  branch names, trace ids.
- **Every verified fact with its source:** the doc URL, `file:line`, or query that proved it, and
  for a number, the query behind it.
- **Every decision with its reason**, and **every reversal** — what was dropped or overridden,
  by whom, and why, so the reader doesn't propose it again.
- **Corrections made mid-session** — "X turned out to be Y, not Z".
- **Code touchpoints** as `file:line` with what each does.
- **Loose ends**, and for each open claim, how to confirm it.

Organise the body by topic, in whatever shape the session's material takes — an unstructured dump
that keeps everything beats a tidy summary that drops it. Restate rather than refer: no "as
discussed above", no "the earlier table". Keep findings (what was true) apart from conclusions
(what was decided).

### 3. Required frame
Around that body, these always appear:

```markdown
---
name: <project>-handoff
title: Session handoff (<start date> → <date>) — <topic>, disposable
kind: project
area: <area>
status: deferred
updated: <date>
---

# Handoff — <topic> (disposable)

- **Status:** deferred <date> — picked up cold by a new session
- **As of <date>, origin/main `<sha>` per repo.** Every state below is a snapshot from then —
  re-check it (§ Resume step 3) before acting on it.
- **Mode:** <brainstorm / investigation / build — and anything the user said about it>
- **Resume by:** reading this file (and `overview.md` if the project has one), re-checking live
  state, then picking up at Next steps.
- **Style:** <preferences the user expressed this session, e.g. "short turns">
- Delete this once the work it hands off is finished or dropped.

## Progress              — the goal in one line; done / in flight / not started, by plan task or unit of work
## Tickets and PRs       — the table below
## Scope + plan context  — folded from the spec files (step 1): approaches incl. rejected + why, decisions, research verdicts, rule text, declined findings

<the body — by topic: facts established (with sources), code touchpoints, …>

## Verification done     — what was proven, with its evidence (test files + counts, CI run, record ids, screenshots), and the recipe to recreate the in-app state
## User-set rules        — verbatim, each with when it was set; they still bind
## Environment           — worktree, each repo's branch + head SHA, ports, ids, running processes, the restart recipe
## Blocked on the user   — what waits on them, or "nothing"
## Next steps            — ordered; what the reader does first
## Caveats / unverified  — judgment calls, sampling limits, anything not checked
```

**Tickets and PRs** — one row per ticket, PR, and thread the work touched, merged and closed
ones included (a merged PR is what the next PR builds on; a closed one is what not to redo):

```markdown
| Item | What | State as of <date> | Branch @ head | To resume |
|---|---|---|---|---|
| <repo>#<n> <url> | <title / role> | open, CI green, 0 threads / merged <date> / closed for parking | `mohammad/<x>` @ `<sha>` | `gh pr reopen <n>`, then update-branch |
| <TICKET> <url> | <what it covers> | <status> | — | — |
```

- **Rules are verbatim.** "Only touch [Testing Party] prospects in Outreach" — a paraphrase is
  how a rule gets broken after compaction.
- **Every state is dated.** "CI green", "approved", "flag off for org X", "no saved flow uses
  this key" are true as of the handoff's date and nothing later. Write them that way, and name
  the command that re-checks each when it isn't obvious.
- **Point, don't copy, for files that outlive the session.** The project's `overview.md` /
  `progress.md` are named, not restated. The session's todo list (`~/.claude/tmp/<slug>/todo.md`)
  dies with `/done`, so it is folded into **Progress**, not pointed at.

---

## § Defer

For a session that **ends** and gets picked up cold by a new one. It closes the session out, so
nothing it held — worktrees, local branches, specs, scratch, claimed tasks — stays behind.

1. Write or refresh the handoff per **The handoff file**, with `status: deferred` and the
   deferred date on its Status line. Teardown deletes the spec files and scratch, so step 1's
   fold-in is mandatory here: the plan's unfinished tasks become Next steps. **Environment** names
   every worktree with each repo's branch — the resume rebuilds from them.
2. **Push every branch.** For each worktree the session worked in, each repo on a `mohammad/`
   branch: push commits its remote lacks (`git -C <repo> log @{u}..`; no upstream →
   `git push -u origin <branch>`). Teardown deletes local branches, so this is what keeps the
   work. **A dirty tree stops here** — list its files and leave that worktree standing; committing
   half-done work is my call.
3. **Close the session's open PRs, keeping their branches.** For each:
   `gh pr close <n> --comment "Parked — handoff: knowledge-base/projects/<project>/handoff.md. Reopen to resume."`
   — never `--delete-branch`, never a merge. A parked PR left open goes stale, collects bot
   reviews, and reads as live work in every todo list and review queue. **Leave a PR in the merge
   queue open** — it's landing — and say so. Then set each row of **Tickets and PRs** to
   `closed for parking`, with its branch, head SHA, and `gh pr reopen <n>`.
4. **Move the session's Linear tickets back to Todo.** A parked ticket left In Progress tells the
   board someone is working on it. For each ticket row in **Tickets and PRs** that is in a started
   state and assigned to me: look up the team's Todo status with `list_issue_statuses` (never
   hardcode it), set it with `save_issue` (`id` + `state`), and add a one-line `save_comment`:
   "Parked — handoff: knowledge-base/projects/<project>/handoff.md." Set the row's state to
   `moved to Todo for parking (was <prior status>)`. Leave Done / Canceled tickets and tickets
   assigned to someone else as they are, and name them in the report.
5. **Run `/done cancel`** (the `done` skill) on those worktrees. Cancel, not the gate: parking
   isn't landing. It releases the session's claimed tasks rather than draining them, and leaves
   PRs and remote branches alone.
6. **Report** the path, the one-line resume command (`/handoff-session resume <project>`), a
   two-line summary of where it stopped, the PRs closed (and any left open), the tickets moved
   to Todo (and any left as they were), and what `/done` tore down (or left standing). Don't
   paste the file back.

---

## § List

`ls -t knowledge-base/projects/*/handoff.md`, plus anything left in `~/.claude/tmp/deferred/`
from before handoffs moved into the knowledge base. Each with its project, its `updated:` date (and how long ago that was), and the first Next
step. None → say so.

## § Resume

1. Fuzzy-match `<fuzzy>` against the handoffs (and the legacy `~/.claude/tmp/deferred/`).
   Ambiguous → run List and ask.
2. Read the whole file, and the project's `overview.md` if there is one.
3. **Re-check everything live before acting — the file is a snapshot.** Days or weeks may have
   passed; treat every state in it as a claim from its **As of** date. Spend one cheap check on
   each, in parallel, using a subagent when the list is long:
   - **PRs** — `gh pr view <n> --json state,mergedAt,headRefOid,mergeStateStatus` and their
     threads. Merged since? Someone pushed (head ≠ the recorded SHA)? A `closed for parking` row
     is expected — not news.
   - **Branches** — still on the remote, and how far behind `main`
     (`git rev-list --count <branch>..origin/main`).
   - **Tickets** — status, assignee, and comments since the date.
   - **Code at the touchpoints** — `git log --oneline <as-of sha>..origin/main -- <files>`: did
     main move under the work? A named symbol still there (grep)?
   - **Environment** — the org / record / flow ids and flags it relies on still exist and still
     read as recorded (`db`, `posthog`).
   - **Findings** stay as recorded unless a Next step depends on one; then re-verify that one.

   Report a short **"Changed since <date>"** list — what moved, and what it does to the plan
   (an approach that's now obsolete, a conflict to merge, a ticket someone else picked up). A
   deferred session's worktree was torn down at § Defer: to build on, `worktree create` one,
   `git switch` each repo to the branch **Environment** names, and `gh pr reopen` a PR closed for
   parking — then update-branch. When work on a ticket that § Defer moved to Todo actually
   restarts, set it back to In Progress (`save_issue`), unless someone else has picked it up.
4. Adopt the file's **Style** line and its **User-set rules**, then open with a short recap:
   where it stopped, what changed since, and the first Next step as a question or proposal. Then
   continue normally. Before a `/compact` it uses `manual-compact`; parking it again refreshes
   this handoff through § Defer.
5. The file stays. When the work is finished, or the user parks it again, **update or delete
   it** (and its index line). A stale handoff that reads as current is worse than none. A legacy
   `~/.claude/tmp/deferred/` file that gets resumed moves into the knowledge base on its first
   refresh.
