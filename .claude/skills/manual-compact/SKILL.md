---
name: manual-compact
description: Get a running session ready for a manual `/compact` without losing what the auto-summary drops — write a checkpoint of its working state (the rules I set, verbatim; the environment and its restart recipe; decisions and reversals; what's blocked on me; where it stopped and the next step) to `~/.claude/tmp/compact/<session id>.md`, then tell me `/compact` is safe. After the compaction a SessionStart hook points the session back at the checkpoint. The session keeps going — nothing is torn down, nothing is written to the knowledge base. Not for parking a session to resume later (that's `handoff-session`). Triggers on "prep for compact", "checkpoint before compacting", "save state before compacting", "I'm going to compact", "/manual-compact".
---

# manual-compact — checkpoint a running session, then compact

Compaction keeps the session but summarises its conversation, and the summary is lossy exactly
where it hurts: rules I set mid-session, the environment (ports, ids, branches, what's running),
reversals, and the precise point where work stopped. This skill writes those down first, so the
compacted session picks up as if nothing happened.

The session **keeps running**. Its worktree, branches, specs, scratch and PRs are all still
there afterwards, which is why this is a checkpoint and not a handoff: it can point at files
rather than copy them. Parking a session to be resumed cold later is `handoff-session`.

## 1. Write the checkpoint

From what the session already established — no new research. One file per session, overwritten
on every run:

```bash
echo $CLAUDE_CODE_SESSION_ID          # then write the id as a literal (bash-literal-paths.md)
mkdir -p ~/.claude/tmp/compact
cat > ~/.claude/tmp/compact/<id>.md <<'CP_EOF'
<the checkpoint>
CP_EOF
```

```markdown
# Compact checkpoint — <topic> (<date>)

## Where it stopped      — the task in hand, its exact state, the last thing done
## User-set rules        — verbatim, each with when it was set; they still bind
## Decisions + reversals — what was decided and why; what was dropped, so it isn't re-proposed
## Environment           — worktree, each repo's branch, PRs, ports, ids, running processes, restart recipe
## Files to re-read      — spec / plan / todo-list / handoff paths, with what each holds
## Blocked on the user   — what waits on them, or "nothing"
## Next steps            — ordered; what the compacted session does first
```

- **Rules are verbatim.** A paraphrase is how a rule gets broken after compaction.
- **Point at files that survive.** The session's spec files, todo list and scratch are still on
  disk, so name them under *Files to re-read* instead of copying them. Copy only what lives in the
  conversation alone.
- **Retain what the summary would drop**: every id, link and branch name in play, every
  mid-session correction ("X turned out to be Y"), and the verified facts the next step leans on.

## 2. Report

The checkpoint's path and one line: "`/compact` is safe now." I run `/compact` — you can't.

## After the compaction

`compact_handoff_hook.py` (SessionStart, matcher `compact`) finds
`~/.claude/tmp/compact/<session id>.md` — compaction keeps the session id — and tells the session
to read it before anything else. Read it in full, re-read the files it names, then continue from
its Next steps. Running this skill again before the next compaction overwrites it.

`/done` deletes the checkpoint at close-out. If the session is parked instead, `handoff-session`
§ Defer folds the checkpoint into the handoff — after a compaction it holds what the
conversation no longer does.

## Guardrails
- **Never compacts and never tears down.** It writes one file in tmp and stops.
- **Never writes to the knowledge base.** A checkpoint is session-scoped and disposable; the
  knowledge base is for context that outlives the session.
