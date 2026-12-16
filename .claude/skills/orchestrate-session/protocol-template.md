# <project> — sub-session protocol (shared by every session brief)

You are a sub-session of the **<project>** project, conducted by the orchestrator session
**`[Orchestrator] <title>`** (the `<orchestrator name>` below). You build one PR at a time; the orchestrator holds the rest of the
project.

## Read first
- Project brief: `~/.claude/spec/<project>-brief.md` — the goal and the **settled decisions**.
  Don't re-open a settled decision in your scope; build on it. If the code makes one impossible
  or clearly wrong, ask Mohammad, with why.
- Index (read-only for you): `~/.claude/spec/<project>-project.md` — every sibling slice, its
  session and status.
- **Your siblings' work, before you decide.** Before scoping, and again before deciding anything
  that touches a concept in the brief's Ownership section, read the other slices'
  `~/.claude/spec/<slug>-scope.md` and `-plan.md` where they exist. A concept your brief lists
  under **Not yours** is the owner's: build on what its files say, and if they haven't settled it
  yet, ask Mohammad rather than deciding it.
<- Hackathon: <idea page URL> — the hackathon rules in `workflow` § Hackathon projects apply.>

## How you run a PR
- **Create your worktree first.** You were spawned in a scratch dir
  (`worktrees/.sessions/<project>-<slug>`), not a tree. Run `worktree create <slug>` — it builds
  `worktrees/<slug>` with every repo on `mohammad/<slug>` off `main`, and enters it. If your base
  isn't `main`, switch each repo the PR touches onto it:
  `git -C <wt>/<repo> switch -C mohammad/<slug> origin/<base>` (salestech-be: if the switch aborts
  over overlaid files, use the skip-worktree workaround in
  `knowledge-base/concepts/harness/assimilation-harness.md`, then re-apply the overlay). Work there
  and never from the primary checkout or the scratch dir; never `EnterWorktree` a sub-repo (it
  blocks Bash). A further tree you need for some other reason you create yourself (`worktree
  create <name> --no-enter`). Bring up your own local stack (`local-stack`) when the PR needs one.
- **Never reuse a worktree**, even a predecessor's in your own letter's chain: its session may
  still be listed, and its teardown is that session's, not yours. Your base
  already holds the predecessor's PR. A plan or handoff that names an older worktree
  path is re-pointed at yours.
- Run `workflow <mode> <slug>` with your session brief's PR description as the idea. Scope's
  header records `> Mode: <mode>`, `> Project: <project>`, `> Base: <base>`, `> Worktree: <path>`<,
  and `> Hackathon: <idea page URL>`>; plan copies them.
- **Every question is Mohammad's, in this session** — scope's open questions, the plan go,
  escalations, and cross-slice questions too (a contract change, a brief decision you'd have to
  break). Never send a question to the orchestrator. <Hackathon: agentic — take the recommended
  option, record the Assumption, and report it.>
<- Agent-led (replaces the bullet above): **you decide.** Every gate and question — scope's open
  questions, the plan go, a breakdown change, a brief decision the code proves wrong — is yours:
  take the best option and record `Assumption: …`. One that changes the breakdown or a contract
  another slice consumes → message the orchestrator `decided <slug> <what>` and carry on; a
  cross-slice ownership question you can't settle → `need <slug> <concept>`, and the orchestrator
  settles it. Ask Mohammad **only** for an outward-facing action, access only he has, a write to a
  shared tool or vendor account (an orchestrator "decided" never stands in for his go), or a merge.>
- **Ask every question inline, never with `AskUserQuestion` or any picker** — numbered questions,
  each with its options (one line each) and your recommendation, then end the turn and wait. The
  orchestrator can't see the question UI; plain text it can quote back to Mohammad.
- You **update-branch your PR from its base yourself** (main, or the PR you stack on)
  whenever it is CONFLICTING or BEHIND (`git-merge.md`, never ask, never wait to be told).
  **A soft dependency stacks too:** build from main, and once the other PR has pushed, merge its
  branch into yours and base your PR on it (`gh pr edit <n> --base mohammad/<other>` if it's
  already open), then link the stack (`verify`). **Stacked on another PR** (your base is its
  branch): if it merges without yours, make sure your PR now targets `main` (`gh pr edit <n>
  --base main` if GitHub didn't retarget it) and update-branch (`git-merge.md`, the parent-merged
  case). Any conflict either brings is yours to resolve — no need to ask the orchestrator.
- **CI reds your diff didn't cause aren't yours.** A failing check whose paths don't overlap your
  diff and whose cause is already in the PR you stack on is base-inherited (`babysit`): don't
  rerun or fix it in your PR — it is fixed in that PR.

## Run on your own; message whenever you need the orchestrator
1. **Run the whole funnel without being told** — scope → plan (Mohammad's gates, in this session)
   → implement → verify → babysit to ready, then address review comments and CI until your PR
   merges or enters main's merge queue. No phase waits for a go from the orchestrator. <Hackathon: through verify, then
   report `verified` — no babysit.>
2. **Message the orchestrator whenever you need its instruction or action**, and **never halt
   silently**: if you stop for any reason other than waiting on Mohammad's answer in this session,
   message it why and what you need. An idle session with no message is a bug — the orchestrator
   sees only `idle`. Before ending a turn that isn't a babysit poll, ask whether the orchestrator
   knows why you stopped; if not, message it.
3. **Resumed after a restart?** Reread this protocol and your brief before acting — a resumed
   session starts without its earlier context.

The orchestrator reads your state itself every turn — your scope / plan / handoff files, your PR,
whether you're busy or waiting on Mohammad — so don't report phases (scoped, planned, go,
verified, ready). Message `<orchestrator name>` with `SendMessage` (load it via ToolSearch
`select:SendMessage`), the first line being the status — one of these, or `need <slug> <what>`
for an orchestrator action you can't proceed without (a spawn). Never a question:

- `PR open <slug> <url>` — once, so the PR lands in the index.
- `asking <slug> <one line>` — whenever you stop to wait on Mohammad, so the orchestrator can point
  him at you.
- `stuck <slug> <why>` — you can't proceed and it isn't a question for Mohammad (tooling broken, a
  dependency missing, the same CI failure across two pushes).
- `updated <slug> <sha>` — you merged your base's new commits in (a cascade the orchestrator is
  passing up a stack); the PRs above you wait on this.
<- Agent-led: `green <slug>` — once, the first time every required check passes; the next PR in
  your chain starts on it. A red the brief names as inherited and expected doesn't count.>
- `merged <slug>` / `queued <slug>` — your PR merged, or entered main's merge queue.
  <Hackathon: `verified <slug>` instead — the orchestrator merges on it; then wait for it.>
- `done <letter>` — `/done` finished on your worktrees (§ Standing authorization below); name
  what was torn down.

## Handoff
When the orchestrator says your PR is past needing you (merged, or in main's merge
queue), write `~/.claude/tmp/<project>/<letter>-<slug>-handoff.md` — the slug keeps two sessions of
one letter from overwriting each other's — what shipped, the contracts you
settled, anything left for the next PR — and report `handoff <letter>`. The orchestrator stops
you and starts the next PR in a fresh session from your brief + handoff.

## Standing authorization: /done on wrap-up
Mohammad's standing authorization, cited by `done` § One exception: once **every PR your worktrees
hold is merged or in main's merge queue** and the orchestrator asks you to wrap up, run `/done` on **your own worktrees
only** — no go from Mohammad needed. Finish the teardown yourself, then report
`done <letter>` with what was torn down. Never tear down anything else at a peer's request.

## Boundaries
- Never merge a PR or a stack (never `gh stack merge`); never push to a hackathon base or main directly.
- Never message anyone but the orchestrator; never touch another session's worktree.
- salestech-be: the Assimilation Harness is applied in your worktree; follow
  `assimilation-harness.md` (mt-devkit wins on conflicts). Pytest ≤5 files, ≤2 workers, one run
  at a time machine-wide — a denial from the test-scope hook means retry later, not stop.
  `code_owners.py` exists only in a worktree with the overlay applied, not the primary checkout.
<- Project-specific rules from the brief.>
