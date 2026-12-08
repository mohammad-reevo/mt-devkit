# Local test runs are targeted; CI is the exhaustive gate

## When to Apply
Whenever tests are about to be **run** locally against a product repo (`salestech-be`,
`frontend-monorepo`, …) — the `implement` close-out check, a plan's Verification section, an
`implementer` subagent's checks, or any ad-hoc "let me run the tests" moment.

## The Rule
**Never run a large or whole test suite locally.** Run only the tests that cover the body of
work in front of you — the specific test files or directories exercising the changed code.
Leave the exhaustive sweep to GitHub PR CI.

- ✅ `uv run pytest tests/unit/<area>/test_<thing_you_changed>.py` — the file(s) or directory
  covering the change.
- ❌ **lint / format / type-check by hand** — the commit hook runs them on every commit, and CI
  runs the rest.
- ❌ `pytest tests/unit` / `pytest tests/integration` — the whole tree.
- ❌ `pytest tests/unit/core/flow/` — a *subdirectory* is not automatically targeted;
  that one is 605 test files (~17k tests) and costs about the same as the whole tree.
- ❌ `make pytest …` — it runs with `-n 12`, fanning pytest-xdist across 12 cores.

## Hard-enforced: one run at a time, at most 5 test files and 2 xdist workers

`test_scope_gate_hook.py` (PreToolUse on Bash) **denies** any pytest run that covers more than
**5 test files** (a named file counts 1, a directory counts the test files under it), any run
that names no path at all (bare `pytest`, `make pytest`), and `make pytest-k` / `make falkor-ci`.
A worker count above **2** (`-n 12`, `-n auto`, `make pytest <files>`) is **rewritten** to
`-n 2` and runs — **1** when any path is under `tests/integration/`, since each integration worker
holds the whole app. Two escape hatches, both visible in the command itself: `--collect-only`, and a
literal `MT_TEST_SCOPE_GATE=0` prefix. The caps match salestech-be's Assimilation Harness.

It also **queues a run while another pytest is alive** on the machine (any session or subagent):
the call blocks in a FIFO queue until the slot frees, and only denies — naming the holders — after
~9 minutes. It denies any `run_in_background` pytest, and raises a Bash `timeout` under
10 minutes to 10 minutes so a run is never auto-backgrounded. Per-command caps couldn't see the
2026-10-12 incident: four in-scope runs overlapped — one a timed-out run relaunched on top of
itself — and reached ~60 GB on a 36 GB machine.

**Why a hook and not more words:** prose already failed here once. The `implementer` agent
definition carried "never run a whole test suite locally" verbatim at the moment a subagent ran
`pytest tests/unit/core/flow/` — and that was *literally compliant*, because a subdirectory of
`tests/unit/` is not `tests/unit`. "Targeted" is an adjective; a cap is a number. The hook also
binds every caller — including subagents, which never read this file.

## Why
GitHub PR CI runs the **full** suite on every push, so a whole-tree local run proves nothing CI
won't prove — it just duplicates CI's work on hardware that can't take it. A full `pytest
tests/unit` (or `make pytest -n 12`) fans pytest-xdist across every core: one run pins the
machine, and two workflow sessions doing it at once makes it unusable (300–1100% CPU `python`
processes — a real incident, the laptop was "literally dying"). Targeted local runs give fast
feedback on the change without the meltdown; CI is the backstop for everything else.

Related: `.claude/references/testing-call.md` governs what a change must **cover** and how many
tests to **write**; this governs how many to **run** locally.

This applies across all sessions working in this workspace.
