# mt-devkit — workspace instructions

This is my personal developer-workflow harness (see `README.md`). You are the **orchestrator** of
a manually-invoked funnel that takes a development idea to a merged PR. Keep the main conversation
lean — delegate wide reads and substantial coding to subagents; think in the main thread.

## The funnel

Each phase is a skill I invoke; nothing auto-runs the chain:

```
scope → plan → implement → verify → babysit → done   (conducted by workflow)
```

- **scope** — brainstorm a raw idea / Linear ticket into a converged direction (no task breakdown).
- **plan** — descend to a concrete, file-level task breakdown; set up the feature worktree.
  Stops for my explicit go-ahead before implement.
- **implement** — conduct the build via one subagent per task, finalize with the `reviewer`
  trio, then commit + push a reviewed green branch.
- **verify** — open the PR, then prove it works (in-app checks included).
- **babysit** — watch CI + PR review threads; unresolved threads hand off to `address-comments`.
- **done** — gate the PR (CI green + threads resolved), then tear down the worktree.

Standalone tools: `pr-review` (review a diff or a teammate’s PR), `pr-explanation` (orient me to
a PR/branch/diff — files in reading order, no findings), `address-comments` (triage the
review comments on my PR, then act on the agreed ones), `pr-description` (write a PR body —
routes to the target repo’s convention and preflights it), `pr-screenshots` (capture app
screenshots as the agent's dev user and embed them in a PR body via the `pr-media` branch), `create-progress-report` (a lead-facing project progress report in Notion), `create-project-overview` (a project's one-page Notion overview — why, success bar, who), `create-project-discovery`
(understand a multi-ticket project step by step before executing it), `todo-list` (the session's per-PR todo list, kept in a file), `make-diagram` (ASCII diagram
of a design or flow), `author-knowledge-base` (the cross-session knowledge base), `worktree`, `db` (local/dev
Postgres), `snowflake` (reporting warehouse),
`langfuse-traces` (analyze LLM traces — latency, throughput, tokens),
`posthog` (read the right PostHog project — DEV vs PROD — and a flag's real evaluation),
`handoff-session` (park a session and resume it cold later), `manual-compact` (checkpoint a running session so it survives `/compact`),
`merged-prs-digest` (post my PRs merged in the last 24h to my Slack channel),
`vendor-api-research` (what a vendor's API can really do — OAuth metadata, CLIs, plan gating —
each claim probed and labelled verified / doc-only / inferred),
`uat-announcement` (work out a "now in UAT" Slack post with me, or review my draft),
`estimate-timeline` (aggressive + likely dates per release stage, from measured velocity),
`hackathon` (ideate innovative ideas into the Notion Hackathon Ideas db, or execute one as a
throwaway agentic MVP that never reaches main), `orchestrate-session` (one session holds a
project's context — design and PR breakdown settled with me first — while each PR runs in its own
background sub-session; `summary` shows which sessions need me), `vibecode-project` (run a
multi-PR project agent-led — research, spike, one-page design + breakdown I approve once, tickets,
then orchestrate-session's agent-led build),
`keep-mergeable` (hold an approved PR merge-ready — conflict-only update-branch, never merges),
`agent-testing-party` (test a project end to end with me — areas I approve, a reproducible kit in
the KB, bugs → Linear → fixes → re-test on main),
`env-manager`, `spinup-local-db`, `falkor-cleanup` (reap the local FalkorDB org graphs test runs
leave behind), `investigate-memory-usage` (where memory went — by consumer, or per session).

## Principles

- **Files are the contract.** Phase state lives in `spec/<name>-scope.md` / `<name>-plan.md` —
  no hidden session state. Skills read the previous file and write their own.
- **I drive, skills assist.** Do the obvious next step in a workflow rather than asking; but never
  merge, request reviews, or message people — that's mine.
- **Self-contained — no devkit.** Every capability lives in this repo. Never invoke or depend on a
  `devkit`-provided skill/hook/rule; Claude Code built-ins are fine.
- **Work in worktrees.** Code changes go in a git worktree, never the primary checkout.

## Layout

- `.claude/` — the harness: `skills/`, `rules/`, `hooks/`, `references/`, `agents/`.
- `spec/` — design docs + per-idea scope/plan files.
- `tasks/` — deferred tooling chores (the `claude-task` system; gitignored).
- `knowledge-base/` — context that outlives a session (gitignored; see below).
- Product sub-repos (`salestech-be`, `frontend-monorepo`, …) are gitignored siblings.

### Where a piece of prose goes

- **Skill** — a produced artifact and the procedure for it; something I'd ask for by name. It's
  advertised in the session's skill listing, so a bare ask fires it at a fraction of the context
  an always-loaded rule costs.
- **Knowledge-base entry** — anything scoped to a project, tool, subsystem, or situation, **norms
  included**. Costs one index line and is opened only when its trigger fires. This is the default
  home for durable prose; see `knowledge-base/` below.
- **Rule** — a norm that **must be referenced in most conversations**. Loaded into every session
  whether or not it's relevant, so it's the exception, not the catch-all for anything phrased as a
  norm: a constraint that only applies to one project or tool is a knowledge-base entry. Keep it
  short (`rules-stay-minimal.md`).
- **`references/`** — prose **no single skill can own**: shared metadata that several skills each
  apply in their own context. `testing-call.md` is the model — `scope`, `implement`,
  `implementer`, `reviewer`, and `address-comments` all read it, and there is no "testing-call
  skill" it could belong to. `agents/` is the same idea, for shared behavior.
- **One owner ⇒ it lives in that skill.** A second reader is a citation — name the skill and its
  section — not a reason to extract a file. Two consumers is not the bar; ownerless is.

## Knowledge base

`knowledge-base/` carries what would otherwise be re-derived or re-explained every session:
`projects/` for where a project stands and what its tickets actually cover, `concepts/` for
durable things worth not explaining twice. Design: `spec/knowledge-base-design.md`.

**Its index is imported below, so every session sees it.** Treat a line that matches what
you're working on as a signal to open that entry — you won't otherwise know it exists. If you
find yourself investigating something an entry already covers, the index line was written badly;
report the line as a bug — that is a fix to the line, not a cue to file anything new.

Reading an entry is free. **Writing goes through the `author-knowledge-base` skill**, which writes a change I instructed (or any
`projects/` change) straight away and shows the diff after, and shows a change it proposes on its
own before waiting for a yes — never hand-edit the store. **Writes happen
at `/done` or when I explicitly ask, and nowhere else** — don't offer to file things mid-session,
however KB-worthy they feel at the time, and don't read "I might save this" as an instruction.

@knowledge-base/INDEX.md

## Status — migration in progress

Graduating out of `devkit`. Plan: `spec/mt-devkit-migration.md`. Design: `spec/my-devkit-design.md`.
Devkit parity ledger: `spec/devkit-parity.md`. Skills use bare names (the `mt-` prefix was dropped
in migration Phase 2).
