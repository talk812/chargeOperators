#!/usr/bin/env python3
"""Fail when operators change unless version is a greater integer.

The app downloads a new catalog only when version increases.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
    )


def die(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def load_catalog(rev):
    result = git("show", f"{rev}:ChargingOperators.json")
    if result.returncode != 0:
        detail = result.stderr.decode().strip() or "git show failed"
        die(f"{rev}: cannot read ChargingOperators.json ({detail}).")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        die(f"{rev}: ChargingOperators.json is not valid JSON ({exc}).")
    if not isinstance(data, dict) or not isinstance(data.get("operators"), list):
        die(f"{rev}: ChargingOperators.json must be an object with an operators array.")
    return data


def parent_of(rev):
    result = git("rev-parse", "--verify", f"{rev}^")
    if result.returncode != 0:
        return None
    return result.stdout.decode().strip()


def operators_blob(data):
    return json.dumps(data["operators"], ensure_ascii=False, sort_keys=True)


def version_error(old, new):
    old_version = old.get("version")
    new_version = new.get("version")
    if not isinstance(old_version, int) or isinstance(old_version, bool):
        return f"parent version must be an integer (got {old_version!r})."
    if not isinstance(new_version, int) or isinstance(new_version, bool):
        return (
            f"version must be an integer so the app can compare it "
            f"(got {new_version!r}). Set version to an integer greater than {old_version}."
        )
    if operators_blob(old) == operators_blob(new):
        return None
    if new_version > old_version:
        return None
    return (
        f"operators changed but version went from {old_version} to {new_version}. "
        f"Set version to an integer greater than {old_version}. "
        f"The app downloads a new catalog only when version increases."
    )


def check_revision(rev):
    parent = parent_of(rev)
    if parent is None:
        return None
    return version_error(load_catalog(parent), load_catalog(rev))


def revisions_to_check(argv):
    if len(argv) == 2 and argv[0] == "--commit":
        return [argv[1]]
    if argv:
        die("usage: check_catalog_version.py [--commit SHA]")
    base = os.environ.get("CATALOG_BASE", "").strip()
    if base and set(base) != {"0"}:
        listed = git("rev-list", "--reverse", "--first-parent", f"{base}..HEAD")
        if listed.returncode != 0:
            detail = listed.stderr.decode().strip() or "git rev-list failed"
            die(f"cannot list commits {base}..HEAD ({detail}).")
        commits = [line for line in listed.stdout.decode().splitlines() if line]
        return commits
    head = git("rev-parse", "HEAD")
    if head.returncode != 0:
        die("cannot resolve HEAD.")
    return [head.stdout.decode().strip()]


def main(argv):
    failures = []
    revisions = revisions_to_check(argv)
    for rev in revisions:
        message = check_revision(rev)
        if message:
            failures.append(f"{rev}: {message}")
    if failures:
        die("\n".join(failures))
    shown = ", ".join(revisions) if revisions else "nothing"
    print(f"ok: version increased when operators changed ({shown})")


if __name__ == "__main__":
    main(sys.argv[1:])
