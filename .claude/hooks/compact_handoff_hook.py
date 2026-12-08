#!/usr/bin/env python3
"""Compact checkpoint: after a compaction, point the session back at its checkpoint.

`manual-compact` writes a checkpoint of a running session's working state to
~/.claude/tmp/compact/<session_id>.md before a manual /compact. Compaction keeps the
session id, so on SessionStart with source "compact" this hook finds that file and
injects "read <checkpoint> first" as additional context -- the auto-summary drops
environment details and rules set mid-session, and the checkpoint is where they survive.

(The filename predates the move out of `handoff-session`; it stays because
~/.claude/settings.json registers this path.)

No checkpoint, or any other source -> no output, so a session that never wrote one
is untouched.

MT_COMPACT_CHECKPOINT_DIR overrides the checkpoint directory (the probe uses it).

Runs under /usr/bin/python3 (macOS system Python 3.9): keep 3.9-compatible.
"""
import json
import os
import sys

CHECKPOINT_DIR = os.environ.get(
    "MT_COMPACT_CHECKPOINT_DIR", os.path.expanduser("~/.claude/tmp/compact"))


def main():
    payload = json.load(sys.stdin)
    if payload.get("source") != "compact":
        return
    session_id = payload.get("session_id") or ""
    checkpoint = os.path.join(CHECKPOINT_DIR, os.path.basename(session_id) + ".md")
    if not session_id or not os.path.isfile(checkpoint):
        return
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": (
            "This session was just compacted. Before anything else, read its checkpoint "
            "`" + checkpoint + "` in full, then the files it lists under Files to re-read: it "
            "holds the environment, the rules the user set (verbatim -- they still bind), "
            "what is blocked on the user, and the next step. Resume from its Next steps."),
    }}))


if __name__ == "__main__":
    main()
