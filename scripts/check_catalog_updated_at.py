#!/usr/bin/env python3
"""Fail when updatedAt is not a real calendar day YYYY-MM-DD."""

import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CALENDAR_DAY = re.compile(r"\d{4}-\d{2}-\d{2}\Z")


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
    if not isinstance(data, dict):
        die(f"{rev}: ChargingOperators.json must be a JSON object.")
    return data


def updated_at_error(data):
    value = data.get("updatedAt")
    if isinstance(value, str) and CALENDAR_DAY.fullmatch(value):
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            return (
                f"updatedAt is {value!r}, which is not a real calendar day. "
                f"Use YYYY-MM-DD, for example 2026-10-13."
            )
        return None
    return (
        f"updatedAt is {value!r}. "
        f"Use a calendar day YYYY-MM-DD, for example 2026-10-13. "
        f"Do not use an ISO timestamp."
    )


def revisions_to_check(argv):
    if len(argv) == 2 and argv[0] == "--commit":
        return [argv[1]]
    if argv:
        die("usage: check_catalog_updated_at.py [--commit SHA]")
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
        message = updated_at_error(load_catalog(rev))
        if message:
            failures.append(f"{rev}: {message}")
    if failures:
        die("\n".join(failures))
    shown = ", ".join(revisions) if revisions else "nothing"
    print(f"ok: updatedAt is YYYY-MM-DD ({shown})")


if __name__ == "__main__":
    main(sys.argv[1:])
