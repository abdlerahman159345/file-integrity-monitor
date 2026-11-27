#!/usr/bin/env python3
"""
file integrity monitor

takes a snapshot of a folder (a hash of every file in it) and later tells
you if anything changed, was added or got deleted. handy for noticing when
something touches files it should not.

usage:
    python3 fim.py init  <folder>     # save a baseline
    python3 fim.py check <folder>     # compare against the baseline
    python3 fim.py reset <folder>     # throw the baseline away
"""
import argparse
import hashlib
import json
import os
import sys
import time

BASELINE_NAME = "baseline.json"
CHUNK = 64 * 1024

# folders nobody wants to watch
SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode", "node_modules"}


def hash_file(path):
    """sha256 of a file, read in chunks so big files dont eat all the ram"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def scan(folder):
    """walk the folder and return {relative path: sha256}"""
    folder = os.path.abspath(folder)
    hashes = {}
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(files):
            full = os.path.join(root, name)
            rel = os.path.relpath(full, folder)
            if rel == BASELINE_NAME:
                continue  # dont hash the baseline itself
            try:
                hashes[rel] = hash_file(full)
            except OSError:
                # locked or unreadable file, skip it
                continue
    return hashes


def baseline_path(folder):
    return os.path.join(os.path.abspath(folder), BASELINE_NAME)


def save_baseline(folder, hashes):
    data = {
        "folder": os.path.abspath(folder),
        "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "files": hashes,
    }
    with open(baseline_path(folder), "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)


def load_baseline(folder):
    with open(baseline_path(folder)) as f:
        return json.load(f)


def diff(old, new):
    """compare two {path: hash} dicts, return (changed, added, removed)"""
    changed = [p for p in old if p in new and old[p] != new[p]]
    added = [p for p in new if p not in old]
    removed = [p for p in old if p not in new]
    return sorted(changed), sorted(added), sorted(removed)


def cmd_init(args):
    folder = args.folder
    if not os.path.isdir(folder):
        sys.exit("not a folder: %s" % folder)
    hashes = scan(folder)
    save_baseline(folder, hashes)
    print("baseline saved to %s" % baseline_path(folder))
    print("%d files hashed" % len(hashes))


def cmd_check(args):
    folder = args.folder
    if not os.path.isfile(baseline_path(folder)):
        sys.exit("no baseline here yet, run: python3 fim.py init %s" % folder)

    baseline = load_baseline(folder)
    old = baseline["files"]
    new = scan(folder)
    changed, added, removed = diff(old, new)

    print("baseline from %s (%d files)" % (baseline["saved_at"], len(old)))
    print()

    if not changed and not added and not removed:
        print("all good, nothing changed")
        return

    for p in changed:
        print("CHANGED  %s" % p)
    for p in added:
        print("ADDED    %s" % p)
    for p in removed:
        print("REMOVED  %s" % p)
    print()
    print("%d changed, %d added, %d removed" % (len(changed), len(added), len(removed)))

    if args.update:
        save_baseline(folder, new)
        print("baseline updated")
    else:
        # so scripts can tell something happened
        sys.exit(1)


def cmd_reset(args):
    path = baseline_path(args.folder)
    if os.path.isfile(path):
        os.remove(path)
        print("baseline deleted")
    else:
        print("no baseline here anyway")


def main():
    parser = argparse.ArgumentParser(
        description="watch a folder and report files that changed, appeared or disappeared")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="save a baseline of the folder")
    p_init.add_argument("folder")
    p_init.set_defaults(func=cmd_init)

    p_check = sub.add_parser("check", help="compare the folder against the baseline")
    p_check.add_argument("folder")
    p_check.add_argument("--update", action="store_true",
                         help="accept the current state as the new baseline")
    p_check.set_defaults(func=cmd_check)

    p_reset = sub.add_parser("reset", help="delete the baseline")
    p_reset.add_argument("folder")
    p_reset.set_defaults(func=cmd_reset)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
