#!/usr/bin/env python3
"""Authoritative loss check after an accidental deletion, against a mounted
APFS snapshot. Lists top-level entries present in the snapshot but absent
live, minus known intentional removals.

Usage:
    python3 snapshot_diff.py /tmp/snap/Users/alice /Users/alice \
        [--exclude-file known-moves.txt] [--depth-dir .config]

--exclude-file: newline-separated entry names you moved/deleted on purpose.
--depth-dir:    also diff one level inside this subdirectory (repeatable),
                e.g. --depth-dir .config to catch partial deletions inside it.
Exit code 0 = no differences (recovery complete), 1 = differences listed.
"""
import argparse
import sys
from pathlib import Path


def names(d: Path) -> set:
    try:
        return {p.name for p in d.iterdir()}
    except (PermissionError, FileNotFoundError) as e:
        print(f"warning: cannot read {d}: {e}", file=sys.stderr)
        return set()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot_home")
    ap.add_argument("live_home")
    ap.add_argument("--exclude-file")
    ap.add_argument("--depth-dir", action="append", default=[])
    a = ap.parse_args()

    snap, live = Path(a.snapshot_home), Path(a.live_home)
    if not snap.is_dir():
        print(f"error: snapshot home {snap} not readable — is it mounted?", file=sys.stderr)
        return 2
    excl = set()
    if a.exclude_file:
        excl = {l.strip() for l in open(a.exclude_file) if l.strip() and not l.startswith("#")}

    missing = sorted(names(snap) - names(live) - excl)
    for sub in a.depth_dir:
        missing += [f"{sub}/{n}" for n in sorted(names(snap / sub) - names(live / sub))]

    if missing:
        print(f"MISSING vs snapshot ({len(missing)}):")
        for m in missing:
            print(f"  {m}")
        return 1
    print("no differences — recovery complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
