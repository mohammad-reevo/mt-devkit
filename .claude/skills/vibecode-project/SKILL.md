---
name: vibecode-project
description: Run a multi-PR project agent-led, end to end, with me reviewing once — the agent researches the code and any vendor in parallel, spikes the vendor if an account exists, writes a one-page design and a PR breakdown, gets my single go, files the Linear tickets, then hands the build to orchestrate-session in its agent-led mode, where sub-sessions decide for themselves and come to me only for outward-facing actions, access only I have, or merges. Parks whatever is blocked (a vendor spike, release setup) in a knowledge-base handoff and keeps workflow notes for the next run. The agent-led counterpart of create-project-discovery (where I lead and read every step); builds on orchestrate-session rather than replacing it. Modelled on the Salesloft sequences integration (Dec 2026). Triggers on "vibecode <project>", "run this project agent-led", "take the helm on <project>", "/vibecode-project".
---

# vibecode-project — an agent-led project, one review from me

For a multi-PR project I want built **without supervising each step**: the agent decides, and my
gates are the one-page design (with its PR breakdown) and the PR reviews. Nothing else reaches me
unless it is a real tradeoff, an outward-facing action, access only I have, or a merge.

**Pick the right tool.** `create-project-discovery` when I want to lead and read every step (eng
doc, implementation doc, reviewer loop). `orchestrate-session` on its own when the design is
already settled. This skill when I hand over the helm.

Reference run: the Salesloft sequences integration — `knowledge-base/projects/salesloft-sequences/`
(design + handoff), 12 PRs, Linear CRMF-3543.

## Files

| File | What |
|---|---|
| `knowledge-base/projects/<project>/design.md` | the one-page design — my review gate |
| `~/.claude/spec/<project>-brief.md`, `-project.md` | orchestrate-session's brief and index (§ 6) |
| `~/.claude/tmp/<project>/` | protocol, session briefs, handoffs, research output |
| `~/.claude/tmp/<project>/workflow-notes.md` | how this run went — decisions, gotchas, lessons |
| `knowledge-base/projects/<project>/handoff.md` | whatever is parked at the end (§ 8) |

KB writes go through `author-knowledge-base` (a `projects/` write lands first, shown after). A
Bash command whose *text* mentions a knowledge-base path trips the KB write hook even when it only
reads — write scratch with the Write tool, and the KB file with `MT_KB_WRITE=1 cat > … < scratch`.

## 1. Frame — one short exchange

Settle, in one turn (`discussion-turns.md`), only what blocks research: the goal in a sentence, the
reference to mimic (e.g. "the Outreach integration"), the sources that win on conflict, and any
constraint I already hold (a flag policy, a contract, a deadline). Decide everything else yourself
as `Decided: <x> — <why>`. Start `workflow-notes.md` with the agreed working model.

## 2. Research — parallel, before any design

Launch in one message, in the background:

- **Code seam** (`Explore`): how the reference is built — ports / interfaces, registration
  touchpoints, flags, every place outside its own module that hardcodes it (each a leak the new
  thing must handle), and any assumption baked into the shared layer.
- **Vendor** (a research agent told to read and follow `.claude/skills/vendor-api-research/SKILL.md`):
  each capability the design needs, labelled verified / doc-only / inferred, plus app approval,
  plan gating, trials and rate limits.
- **Demand** (optional, when asked): who wants it — Slack / Notion / Linear, one line per company.

Report the verdict, not the dumps: buildable or not, the gaps, and what an account would verify.
**A gap the vendor can't fill is not emulated** — the capability is simply not declared.

## 3. Spike — only with a real account

A vendor account or test org exists → spike before designing on doc-only claims: read-only probes
first, my go before any write, fake records only. No account → design on the docs, label every
claim `doc-only`, and carry the spike checklist into the design and later the handoff (§ 8).
Helping me get access (partner applications, an email draft, the vendor's licence terms read for
anything we'd violate) is part of this step; sending anything outward stays mine.

## 4. One-page design + PR breakdown — my gate

A background agent drafts the design from the research and the code; you review and file it in the
KB. Under ~150 lines: goal and non-goals, a capability matrix (endpoint, declared yes/no, label),
the concept mapping (reference ↔ new ↔ neutral), state and event mappings with ambiguities
flagged, touchpoints, the PR stack, and a per-PR spike checklist.

**The breakdown** — one capability per PR, declared with its adapter; stacks branch as a tree from
the shared base (e.g. connection → client, then outbound and inbound stacks in parallel); FE PRs
to main. Before presenting it, check:

- **Anything two stacks need lives in their common base** — models, mappers, a shared directory.
  Grep what each later slice's shared *constructors* require, not only what it reads (the
  Salesloft miss: a resolver needed `created_source` from PR 4 on, so the enum had to sit under
  both stacks).
- **Cross-repo type changes follow the latest precedent PR's file list** — the FE "add the entry"
  step is label-only, the use comes after the regen (`concepts/release/cross-repo-api-change-order.md`).
- **Vendor licence constraints** (minimum scopes, no logo without permission, no data hoarding)
  land as design rules.

Present the design and the breakdown together and **wait for my one go**. A team-facing Notion
summary only when I ask for one.

## 5. Tickets — at approval

Via `linear-tickets`: a parent for the project and one sub-issue per PR in the breakdown, in the
project I name. Each session references its ticket in its PR, so Linear links them itself.

## 6. Build — hand off to orchestrate-session

Run `orchestrate-session` with the brief and index carrying `> Agent-led: vibecode-project`. Its
§ Agent-led covers what changes: § 2 is already done here, sub-sessions decide, pacing is
pushed + green, and the heartbeat runs. Its § 1 still applies for names — ask me to `/rename`
this session to `[Orchestrator] <title>`.

While it runs, keep `workflow-notes.md` current: every decision I make, every correction, every
gotcha. They are the material for improving this skill.

## 7. Merge — mine

I review and merge, stack by stack. The orchestrator verifies each merge on `origin/main` before
acting on it, restacks the next stack after a squash merge, links it as a native stack once its
bottom targets main, and wraps up each session after its PR merges.

## 8. Close

Write `knowledge-base/projects/<project>/handoff.md` (via `author-knowledge-base`) for whatever is
blocked on me or a vendor — the spike checklist per merged PR, release setup in order (credentials,
approvals, deploy, post-deploy checks, flag rollout), legal questions — **without** parking this
session. The session ends with `/done`, which is mine.

## Guardrails

- **One review gate, not none.** The design + breakdown always waits for my go.
- **Never** merge, request reviews, message people, or send anything to a vendor. Never write to a
  vendor account or a shared tool (PostHog flags, SSM) without my explicit go for that write — and a
  sub-session that was told a write is "decided by the orchestrator" still waits for mine.
- **Doc-only stays labelled** until a spike proves it.
- **No emulation** of a capability the vendor lacks; don't declare it.
