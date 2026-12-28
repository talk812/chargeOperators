#!/usr/bin/env python3
"""Check notification OTA provenance before publication, using local Git history."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = "parsing/notification-rules.json"
MAIN = "refs/remotes/origin/main"


def commit_sha(value):
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", value):
        raise argparse.ArgumentTypeError("expected a commit SHA (7–40 hex digits)")
    return value.lower()


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", repo, *args], check=True, capture_output=True
    ).stdout


def resolve(repo, sha):
    full = git(repo, "rev-parse", "--verify", f"{sha}^{{commit}}").decode().strip()
    if not full.startswith(sha):
        raise ValueError(f"{sha} does not identify commit {full}")
    return full


class Rejected(Exception):
    """A real validation rejection (exit 1)."""


def fail(message):
    raise Rejected(message)


def rules_version(data, label):
    try:
        value = json.loads(data).get("version")
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"{label}: {RULES} is not a valid JSON object ({exc}).")
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{label}: version must be an integer (got {value!r}).")
    return value


def blob_or_none(repo, rev, path):
    """Return the blob, or None only when the path is absent from that commit."""
    listed = git(repo, "ls-tree", "--name-only", rev, "--", path).decode().strip()
    if not listed:
        return None
    return git(repo, "cat-file", "blob", f"{rev}:{path}")


def reject_shallow():
    for repo, name in ((ROOT, "chargeOperators"),):
        if git(repo, "rev-parse", "--is-shallow-repository").decode().strip() == "true":
            raise ValueError(f"{name} is a shallow clone; fetch full history before checking.")


def check_increases(candidate, published, label, published_label):
    """Apps ignore rules whose version is not above the one they already cached."""
    if published is None or candidate == published:
        return
    new = rules_version(candidate, label)
    live = rules_version(published, published_label)
    if new <= live:
        fail(
            f"{label}: {RULES} differs from {published_label} but version {new} "
            f"is not greater than {live}. Apps on version {live} would never download it."
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wallet-repo", type=Path, default=ROOT.parent / "ChargingWallet",
                        help="ChargingWallet clone (default: ../ChargingWallet)")
    parser.add_argument("--source-sha", required=True, type=commit_sha,
                        help="ChargingWallet commit merged into origin/main")
    parser.add_argument("--prove", metavar="SHA", type=commit_sha,
                        help="replay a chargeOperators commit instead of the working file")
    parser.add_argument("--base-ref", default=MAIN,
                        help="published ref to compare version against (default: origin/main)")
    args = parser.parse_args()
    reject_shallow()
    wallet = args.wallet_repo.resolve()
    if not (wallet / ".git").exists():
        setup_exit(f"ChargingWallet clone not found at {wallet}. Set --wallet-repo.")

    source = resolve(wallet, args.source_sha)
    tip = git(wallet, "rev-parse", "--verify", MAIN).decode().strip()
    try:
        git(wallet, "merge-base", "--is-ancestor", source, tip)
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 1:
            raise
        fail(f"ChargingWallet {source} is not merged into origin/main ({tip}).")

    original = git(wallet, "cat-file", "blob", f"{source}:shared/{RULES}")
    if args.prove:
        candidate = git(ROOT, "cat-file", "blob", f"{resolve(ROOT, args.prove)}:{RULES}")
    else:
        candidate = (ROOT / RULES).read_bytes()
    label = args.prove or "working tree"
    if candidate != original:
        fail(f"{label}: {RULES} differs from ChargingWallet {source}:shared/{RULES}.")

    # Compare with what is already published: origin/main, or for --prove the replayed commit's parent.
    if args.prove and args.base_ref == MAIN:
        proved = resolve(ROOT, args.prove)
        parents = git(ROOT, "rev-list", "--parents", "-n", "1", proved).decode().split()
        if len(parents) > 1:
            # Fails (exit 2) when the parent object is missing, instead of treating it as nothing published.
            published_rev = git(ROOT, "rev-parse", "--verify", f"{parents[1]}^{{commit}}").decode().strip()
        else:
            published_rev = None  # root commit: nothing published before it
    else:
        published_rev = git(ROOT, "rev-parse", "--verify", f"{args.base_ref}^{{commit}}").decode().strip()
    published = blob_or_none(ROOT, published_rev, RULES) if published_rev else None
    published_label = f"{published_rev[:12]}:{RULES}" if published_rev else "no parent"
    check_increases(candidate, published, label, published_label)
    print(f"ok: {label} matches ChargingWallet {source} on origin/main ({tip})")


def setup_exit(message):
    print(message, file=sys.stderr)
    raise SystemExit(2)


if __name__ == "__main__":
    try:
        main()
    except Rejected as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        setup_exit(f"Git failed in {exc.cmd[2]}: {exc.stderr.decode(errors='replace').strip()}")
    except (OSError, ValueError) as exc:
        setup_exit(str(exc))
