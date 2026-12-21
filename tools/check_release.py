#!/usr/bin/env python3
"""Release guard: python3 tools/check_release.py [--base origin/main]

Fails when the Cursor and Claude plugin versions differ, the version has no CHANGELOG entry, or (with --base) the skill
changed since BASE but the version did not."""
import argparse
import json
import re
import subprocess
import sys

CURSOR, CLAUDE = ".cursor-plugin/plugin.json", ".claude-plugin/plugin.json"


def version(text):
    return json.loads(text)["version"]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", help="git ref of the target branch, e.g. origin/main")
    a = ap.parse_args()
    problems = []
    vc, vl = version(open(CURSOR).read()), version(open(CLAUDE).read())
    if vc != vl:
        problems.append(f"versions differ: {CURSOR}={vc}, {CLAUDE}={vl}")
    if not re.search(rf"^## {re.escape(vc)}\b", open("CHANGELOG.md").read(), re.M):
        problems.append(f"CHANGELOG.md has no '## {vc}' entry")
    if a.base:
        changed = git("diff", "--name-only", f"{a.base}...HEAD", "--", "skills").stdout.split()
        old = git("show", f"{a.base}:{CLAUDE}")
        if changed and old.returncode == 0 and version(old.stdout) == vl:
            problems.append(f"skills/ changed ({len(changed)} files) but the version is still {vl}: bump both plugin.json files and add a CHANGELOG entry")
    print("\n".join(problems) or f"ok: version {vc}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
