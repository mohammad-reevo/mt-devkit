---
name: plan
description: Convergent phase of my personal dev workflow. Consumes ~/.claude/spec/<slug>-scope.md, creates + enters the feature worktree (via worktree) up front, then descends to concrete detail — goals, ordered task breakdown with file-level changes, verification strategy. Writes ~/.claude/spec/<slug>-plan.md for implement to consume. Use after scope has converged on a direction, or directly for small ideas (inline mini-scope).
---

> Personal rebuild — self-contained, no devkit dependency.
> Part of the funnel: **scope → plan → implement → verify → babysit → done**
> (see `~/.claude/spec/my-devkit-design.md`).

# plan — turn a direction into a plan

You are running the **convergent** phase. File paths, function names, schemas — everything
scope banned — is now legal and expected. The output is a plan concrete enough that
implement never has to make a design decision.

## Input check (always first)

Find the idea's existing files — **never re-derive a slug from prose**. Glob
`~/.claude/spec/*-scope.md` and `*-plan.md`, match against the idea, and confirm with me
if more than one could fit. The **name** decided in scope is the slug authority — read it
from the scope file's `> Name:` header (it also matches the filename).

- **`<slug>-plan.md` exists** → revision. Read it **and re-read `<slug>-scope.md`** — the
  scope may have been revised since (kickback loop); diff its Chosen direction against the
  plan before anything else. State where things stand, ask what changed. Revise — don't
  restart. If tasks carry `[x]` marks from a partial implementation: a tick survives only
  if the task's text is unchanged — any task you rewrite, split, or reorder loses its tick
  (note the resets in the plan).
- **Only `<slug>-scope.md` exists** → normal path. Read it; its Chosen direction is your
  brief, its Open questions are your TODO list, its Out of scope is your fence.
- **The scope's Chosen direction records a PR split** → plan one PR per invocation: the one I
  name (default: the lowest-numbered with no plan file; confirm if ambiguous). Its file is
  `<slug>-<n>-<short>-plan.md`, reading the shared `<slug>-scope.md`; its branch
  `mohammad/<slug>-<n>-<short>`. Plan only that PR's slice of the direction — the other PRs are
  its Out of scope — and its `> Repo:` is that PR's repo. A revision re-reads the shared scope
  and diffs only this PR's lines.
- **Neither exists** → scope-less quick plan. Say so in one line, pick a slug, and capture
  a 3-line mini-scope (problem, direction, out of scope) inline at the top of the plan
  file. Echo the slug + full filename back to me so downstream phases can be pointed at it
  verbatim. Don't force a small idea through ceremony — but if while planning the idea
  turns out NOT to be small (multiple viable directions, unclear goal), stop and recommend
  running scope.

## Set up the worktree (before planning)

Before any planning work, put us in the isolated worktree so research and implement both run
in it (and the worktree gate is satisfied):

- Invoke **`worktree` `create <name>`** — it makes `worktrees/<name>/` with the sub-repos on
  `mohammad/<name>` (env copied + backend-path fixed) and switches the session in. If a worktree
  for `<name>` already exists (a revision, or you made one), it's reused — just confirm we're
  inside it. Skip only if I explicitly say I don't want a worktree.
- (Scope-less quick plan: pick the name first, then this same worktree step.)
- (Split PR: the name is `<slug>-<n>-<short>`. Stacked on another split PR — its `> Base:` is
  that PR's pushed branch — bring the new branch onto it before any edit:
  `git -C <worktree>/<repo> merge origin/<base>`. The same holds for an idea based on an unmerged
  dependency's branch (`workflow` § 1).)
- **Project drive** — skip this step: `workflow` has already created the slice's worktree without
  entering it and dispatches the planner with its path (`workflow` § Project drive).

## The three beats

**Research, breakdown, and the write run in one `planner` agent** (`subagent_type: planner`),
dispatched once the worktree is up, so the deep reading stays out of the main thread. Give it the
scope file path (or the mini-scope), the plan file path, the worktree path, the mode (read from the
scope file's `> Mode:`, per `workflow` § Modes), and any feedback on a previous version. It follows
the three beats below and the file template, and returns the path, a short summary of the finished
PR, the judgment calls it couldn't resolve (options + recommendation), and whether a diagram would
help — it never asks me anything. The main thread keeps presenting the result, asking those calls,
the diagram, and the gate.

**A revision is a fresh `planner`** with my feedback — the plan file is the contract, so it
carries no hidden state from the last dispatch.

### 1. Deep research
This is where real investigation happens — the planner maps the actual code the plan will touch
itself (a subagent can't dispatch Explore): exact files, existing patterns to follow, integration
points, what the tests around this area look like. Scope investigated only far enough to explain the
cause and check each approach's load-bearing assumption; here depth is the point — the plan's tasks
must name real files and real seams, not guesses.

### 2. Resolve and break down
- **Resolve every open question** from the scope — by research where the code answers it,
  by asking me where it's a judgment call. The scoping discussion was my last checkpoint and
  plan runs straight after it, so an ask here is a real interruption: research first, and ask
  only what the code genuinely can't answer. No question survives into the plan unresolved
  unless explicitly marked as a deliberate runtime decision.
- **Break the work into ordered tasks.** Each task: one coherent change with a clear
  done-signal. Small enough to verify independently, big enough to be worth a checkbox.
- **A salestech-be migration is always its own PR.** When the work adds or alters a table,
  split the Tasks into `### PR 1 — migration` (the Liquibase changeset under
  `salestech_be/db/changelog/changes/`, regenerated `schema.sql`, nothing else) and `### PR 2 — code, stacked on PR 1` (model,
  repository, `TableName`, CDC/Debezium exclusion, tests, feature logic). CI's migration-only
  check fails a PR that mixes the two. The mechanics are salestech-be's own and are read, not
  restated: `.claude/skills/db-migration/SKILL.md` (+ its `reference/cdc-awareness.md`) for PR 1,
  `.claude/skills/db-model-repo/SKILL.md` for PR 2 — named in each task's `Follows:` line, per
  `subrepo-skills.md`. In a project drive the migration
  is its own slice instead: don't split — report it, and `workflow` carves the slice out.
- **A part that needs an extra reviewing team is its own PR.** A team beyond the repo default
  gates the whole PR on its review, so that part is split out and reviewed alone. In salestech-be,
  pipe the files the tasks touch to `python3 .claude/harness/code_owners.py owners` (run in the
  worktree's `salestech-be/`; paths on stdin, new files included). Each row names a team beyond the
  catch-all default. Only `required` rows count — `CODEOWNERS`, whose approval `main` enforces; a
  `requested` row (`CODEREVIEWERS`) is auto-requested but never blocks the merge, so it never
  splits a PR and is never raised as a split question. Group the required rows by team. A team needed
  by only part of the PR moves that part into its own `### PR <n> — <team> review`. A team the PR's
  core change needs stays. The split has one shape wherever it's decided — here, in `workflow`
  § Project drive, or after the PR is open (`address-comments`, a CI fix):
  - **The owner PR is minimal, based on `main`, and green on its own** — it carries whatever it
    needs to pass alone (e.g. an enum member, its mirror in the other team's package, a no-op case
    in an exhaustive match, the regenerated `openapi.json`).
  - **The feature PR stacks on it** and needs no other-team review. Never the reverse: an owner PR
    stacked on the feature PR can't land first, and leaves the feature PR red on its own.
  - **Split only when the owner PR makes sense by itself** — a reviewer can read it as a coherent
    change, with the feature PR as context. When carving it out leaves a fragment that only means
    something next to the feature, or the change is technically better whole, keep it combined and
    say why under Decisions. Unsure → ask me (in a plan, the `Pending:` line below).

  When the split changes a PR split the scope already records, or what I asked for, don't make
  it: write `Pending: split <part> into its own PR for <team> review? — recommended: yes` under Decisions, and
  the gate asks me. In a project drive, report it instead, and `workflow` carves the slice out.
- **Kickback rule:** if research shows the chosen direction itself is wrong (not just a detail), the
  planner writes no plan and reports it; stop. Say what broke and recommend re-running scope — don't
  quietly re-scope inside the plan.

### 3. Converge and write
**Draw the shape when it earns one.** The planner says whether it does; the main thread draws it. If
the design is a pipeline with more than one consumer, or ≥3 steps where each step's output feeds the
next, invoke **`make-diagram`** and include its diagram in the walkthrough you hand me with the
finished plan — a fork is far clearer drawn than described, and that walkthrough is where I decide
whether the design is right. That skill owns the grammar *and* the call on when not to draw; don't
hand-roll a diagram here, and don't force one onto a plan that's a list of independent edits.

**Write the file, then ask — not the other way round.** Write
`~/.claude/spec/<slug>-plan.md` and review it with me from there. Don't render the whole plan
into a chat message and hold the write until I approve: a plan I have to reconstruct from prose
is harder to read than the file, and revising a written plan costs nothing. The file existing
is not a commitment to it.

The one thing I still get asked is a **genuine open question that isn't the whole plan** — a
judgment call left over from *Resolve and break down*, a direction that turned out ambiguous, a
decision only I can make. The planner writes each as a `Pending:` line under Decisions with its
recommendation; ask it on its own, get the answer, and re-dispatch the planner with it. Don't
dress the entire plan up as a question in order to ask it. In agentic mode, don't ask: the
planner takes the best-supported option and records it under Decisions as an Assumption (per
`workflow` § Modes).

**Keep the files current while we talk.** Plan discussions pivot, and a plan file describing a
superseded design is worse than none: implement would build it. In the same turn:
- **A decision I make** goes into the plan's Decisions (a direct edit when it's a line, otherwise
  the planner re-dispatch above). A decision that changes direction also goes into the scope's
  Chosen direction.
- **The design moves off what the plan file says** → first make the plan's opening line
  `> STATUS: STALE — <what changed, one line>`, then re-dispatch the planner, or kick back to scope
  if the direction itself moved. implement refuses a plan carrying the marker; the planner drops it
  when it rewrites the file.
- **A research agent reports** → append its conclusion and `file:line` evidence to
  `~/.claude/tmp/<slug>/working-notes.md` under a dated heading.

I should never have to ask whether something was written down.

The file:

```markdown
# <Idea title> — Plan

> Scope: <slug>-scope.md  (or: scope-less — mini-scope below)
> Repo: <repo root the plan targets — where checks and git run>
> Mode: <assistant | agentic | investigate>   (copied from the scope file; kept on revision)
> Project: <project>   (project drive only, with Worktree; omit them otherwise)
> Depends on: <none | other slice's slug>   (project drive or split PR)
> Base: <main | mohammad/<dependency>>   (the PR's base; project drive or split PR)
> Worktree: <worktree path>

## Goals
What done looks like, concretely — concretized from the scope's Chosen direction
(the scope stays at altitude; making it concrete is this skill's job, not invented scope).

## Non-goals
Inherited from scope's Out of scope, plus anything planning excluded.

## Decisions
How each of scope's open questions was resolved, one line each. Agentic mode adds an
`Assumption: <what was decided>` line per call taken without me.

## Tasks
- [ ] 1. <Task name> — files: <paths>. <What changes, specifically.>
      Follows: <repo>/.claude/skills/<name> — only when a sub-repo skill covers it (`subrepo-skills.md`)
      Done when: <observable signal — test passes, endpoint returns X, …>
- [ ] 2. …
Ordered. Dependencies implicit in the ordering; note explicitly if a task
can run out of order.

## Verification
- **Coding checks** — exact commands: tests to run/write (concretized from the scope's Testing
  call — don't invent test scope the scope didn't warrant). No lint or type-check commands — the
  commit hook and CI own those. **Scope the *run* to the
  change** — name the specific test files/dirs covering the new code, never a whole-tree run
  (`pytest tests/unit`, `make pytest`). CI runs the full suite on the PR; local is targeted fast
  feedback only (see `local-test-scope.md`).
- **Manual checks** — what implement's close-out must prove by hand:
  browser flows, API calls, data states.
```

Close by telling me the plan path (we're already in the worktree) and, in one line, the direction
scope chose — scope hands off without asking me, so this is where I first see it. Then
**describe the finished PR** — what a reviewer opens and sees. Go surface by surface: which signatures gain an argument,
which docs gain or lose a section, what is a new file, what rebakes, what stays untouched. Add
anything the plan decided that goes beyond the ticket. A few sentences, or a short list of
surfaces. Then the diagram, if you drew one.

**Never walk me through the tasks.** The file is the task list and I am about to read it, so
"Tasks 1–5 …, Task 6 …" is a second rendering of the same thing — and it is the wrong altitude
for the decision I'm making here, which is whether the design is right (`response-altitude.md`).
What the diff ends up looking like is the one thing the file doesn't hand me at a glance.

Then **stop**. A written plan is not a green light: agreeing the plan is *right* is not me
saying start building. I want a beat to sit with it — implement is mine to trigger, and
`/workflow` enforces the same gate from the conductor's side, applying the mode's rule (per
`workflow` § Modes). If I come back with changes, a fresh planner revises the file in place.

## Guardrails

- **The walkthrough describes the PR, never the tasks.** The file is the task list.
- **Concrete or absent.** A task that says "update the relevant files" isn't a task.
  Every task names its files and its done-signal, or it doesn't go in.
- **The plan decides, implement executes.** If you find yourself writing "decide at
  implementation time", either decide it now or put it in Decisions as an explicit,
  justified deferral.
- **No invented requirements.** Plan what the scope chose. New gaps → ask me, don't pad.
- **Don't plan structure the code doesn't need.** No mandated helper extractions, no extra module for a
  small class, no public entry point without a caller in this PR (`python-service-style.md` § Function
  Granularity). Name the class that owns the behaviour and leave the internal split to the implementer.
- **Content over format.** When revising, change structure freely but never silently drop
  detail — signatures, snippets, and rationale survive edits.
- **One artifact, no state.** No session files, no hooks, no auto-transition (Wave 1: I drive).
