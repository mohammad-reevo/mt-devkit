#!/usr/bin/env python3
"""Squash-merge queue vs a native PR stack: which layers it can drop, and fixing one it did.

Queued together, a native stack can land in one pass: the queue squashes each layer as its
diff against its own base, stacked on the squash below (salestech-be #44825 + #44846,
2026-11-24). But when a parent lands without the layer above it, GitHub retargets that layer to
main and re-checks it as a plain merge. The layer still carries the parent's original commits,
which share no history with the parent's squash, so wherever it edits lines the parent
introduced, git sees the same change twice: the layer is dropped (`merge_conflict`) and every
layer above it with it (`stack_invalidated`) — #44819 -> #44825, 10 files, 2026-11-24.
Against its parent branch the layer is clean, so nothing on GitHub shows the risk beforehand.

  predict <main-ref> <bottom-head> ... <top-head>
      Read-only (`git merge-tree`; writes no ref, changes no worktree). For each layer above
      the bottom, merges its head onto main plus the squash of everything below it — the
      re-check it gets if it lands apart from its parent — and prints `safe` or `AT RISK`
      with the files that would conflict. The bottom layer is checked against main itself.
      Exit 1 when any layer is at risk or the bottom conflicts with main.

  remerge <parent-final-head> [--onto origin/main]
      Run in a dropped layer's checkout, after its parent has squash-merged. Merges `--onto`,
      then resolves each conflicted file three-way with the parent's final head as the base:
      ours = this branch, theirs = main. That base is exact — it holds every line both sides
      share — so the result is clean unless main changed the same lines since. Commits the
      merge when everything resolves; never pushes. Generated files are left conflicted for
      regeneration. Exit 1 when anything is left for a human.
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

GENERATED = {"openapi.json", "schema.sql"}


def git(*args: str, check: bool = True) -> "subprocess.CompletedProcess[bytes]":
    return subprocess.run(["git", *args], capture_output=True, check=check)


def out(*args: str) -> str:
    return git(*args).stdout.decode().strip()


def merge_tree(left: str, right: str) -> "tuple[str, List[str]]":
    """The merged tree, and the conflicting files (empty when the merge is clean)."""
    merged = git("merge-tree", "--write-tree", "--name-only", "--no-messages", left, right, check=False)
    if merged.returncode not in (0, 1):
        sys.exit(f"git merge-tree {left} {right} failed: {merged.stderr.decode().strip()}")
    lines = merged.stdout.decode().split("\n")
    return lines[0], sorted({line for line in lines[1:] if line}) if merged.returncode == 1 else []


def predict(main_ref: str, heads: List[str]) -> int:
    main_commit = out("rev-parse", main_ref)
    _, conflicts = merge_tree(main_commit, heads[0])
    if conflicts:
        print(f"layer 1 ({heads[0]}): conflicts with {main_ref} — update-branch it first")
        for path in conflicts:
            print(f"  {path}")
        return 1
    print(f"layer 1 ({heads[0]}): clean against {main_ref}")
    at_risk = False
    for index in range(1, len(heads)):
        # heads[index - 1] carries every layer below, so its merge into main is their squash.
        below_tree, _ = merge_tree(main_commit, heads[index - 1])
        below = out("commit-tree", below_tree, "-p", main_commit, "-m", f"squash of layers 1-{index}")
        _, conflicts = merge_tree(below, heads[index])
        layer = f"layer {index + 1} ({heads[index]})"
        if not conflicts:
            print(f"{layer}: safe")
            continue
        at_risk = True
        print(f"{layer}: AT RISK — {len(conflicts)} file(s) conflict if it lands apart from layer {index}")
        for path in conflicts:
            print(f"  {path}")
    return 1 if at_risk else 0


def show(ref: str, path: str) -> Optional[bytes]:
    shown = git("show", f"{ref}:{path}", check=False)
    return shown.stdout if shown.returncode == 0 else None


def remerge(parent_head: str, onto: str) -> int:
    merged = git("merge", "--no-edit", onto, check=False)
    if merged.returncode == 0:
        print(f"merged {onto} cleanly")
        return 0
    conflicted = out("diff", "--name-only", "--diff-filter=U").splitlines()
    if not conflicted:
        sys.exit(f"git merge failed without conflicts: {merged.stderr.decode().strip()}")
    left = []
    for path in conflicted:
        if path.rsplit("/", 1)[-1] in GENERATED:
            left.append(f"{path} (generated — regenerate it)")
            continue
        versions = [show("HEAD", path), show(parent_head, path), show(onto, path)]
        if any(version is None for version in versions):
            left.append(f"{path} (added or deleted on one side)")
            continue
        resolved = three_way(*versions)  # type: ignore[arg-type]
        if resolved is None:
            left.append(f"{path} (main changed the same lines since the parent's last merge)")
            continue
        with open(path, "wb") as handle:
            handle.write(resolved)
        git("add", path)
        print(f"resolved {path}")
    if left:
        print("left for a human:")
        for item in left:
            print(f"  {item}")
        return 1
    git("commit", "--no-edit")
    print(f"committed the merge of {onto}: {out('rev-parse', '--short', 'HEAD')}")
    return 0


def three_way(ours: bytes, base: bytes, theirs: bytes) -> Optional[bytes]:
    """The merged bytes, or None when ours and theirs changed the same lines."""
    with tempfile.TemporaryDirectory() as scratch:
        paths = []
        for name, content in (("ours", ours), ("base", base), ("theirs", theirs)):
            path = Path(scratch) / name
            path.write_bytes(content)
            paths.append(str(path))
        merged = git("merge-file", "-p", *paths, check=False)
    return merged.stdout if merged.returncode == 0 else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)
    p_predict = sub.add_parser("predict")
    p_predict.add_argument("main_ref")
    p_predict.add_argument("heads", nargs="+")
    p_remerge = sub.add_parser("remerge")
    p_remerge.add_argument("parent_head")
    p_remerge.add_argument("--onto", default="origin/main")
    args = parser.parse_args()
    if args.mode == "predict":
        return predict(args.main_ref, args.heads)
    return remerge(args.parent_head, args.onto)


if __name__ == "__main__":
    sys.exit(main())
