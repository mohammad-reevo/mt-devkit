#!/usr/bin/env python3
"""Probe for compact_handoff_hook.py -- run it, don't reason about it.

    /usr/bin/python3 .claude/hooks/tests/compact_handoff_probe.py

Feeds real SessionStart payloads to the hook as a subprocess, against a scratch
checkpoint directory (MT_COMPACT_CHECKPOINT_DIR), and asserts whether it injects the
checkpoint path. Exits non-zero on the first mismatch.
"""
import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "compact_handoff_hook.py"))


def run(checkpoint_dir, payload):
    env = dict(os.environ, MT_COMPACT_CHECKPOINT_DIR=checkpoint_dir)
    out = subprocess.run([sys.executable, HOOK], input=json.dumps(payload),
                         capture_output=True, text=True, env=env, check=True).stdout
    return json.loads(out) if out.strip() else None


def main():
    with tempfile.TemporaryDirectory() as tmp:
        checkpoint = os.path.join(tmp, "s-live.md")
        with open(checkpoint, "w") as f:
            f.write("# Compact checkpoint\n")

        cases = [
            ("compact with a checkpoint injects", {"source": "compact", "session_id": "s-live"}, True),
            ("startup is ignored", {"source": "startup", "session_id": "s-live"}, False),
            ("resume is ignored", {"source": "resume", "session_id": "s-live"}, False),
            ("no checkpoint stays silent", {"source": "compact", "session_id": "s-none"}, False),
            ("no session id stays silent", {"source": "compact"}, False),
            ("a path-traversal id stays inside the dir", {"source": "compact", "session_id": "../s-live"}, True),
        ]
        for name, payload, expect in cases:
            out = run(tmp, dict(payload, hook_event_name="SessionStart"))
            got = out is not None and checkpoint in out["hookSpecificOutput"]["additionalContext"]
            if got != expect:
                print("FAIL: %s -> %r" % (name, out))
                sys.exit(1)
            print("ok: " + name)


if __name__ == "__main__":
    main()
