#!/usr/bin/env python3
"""Check notification OTA provenance before publication, using local Git history."""

import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wallet-repo", type=Path, default=ROOT.parent / "ChargingWallet",
                        help="ChargingWallet clone (default: ../ChargingWallet)")
    parser.add_argument("--source-sha", required=True, type=commit_sha,
                        help="ChargingWallet commit merged into origin/main")
    parser.add_argument("--prove", metavar="SHA", type=commit_sha,
                        help="replay a chargeOperators commit instead of the working file")
    args = parser.parse_args()
    wallet = args.wallet_repo.resolve()
    if not (wallet / ".git").exists():
        sys.exit(f"ChargingWallet clone not found at {wallet}. Set --wallet-repo.")

    source = resolve(wallet, args.source_sha)
    tip = git(wallet, "rev-parse", "--verify", MAIN).decode().strip()
    try:
        git(wallet, "merge-base", "--is-ancestor", source, tip)
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 1:
            raise
        sys.exit(f"ChargingWallet {source} is not merged into origin/main ({tip}).")

    original = git(wallet, "cat-file", "blob", f"{source}:shared/{RULES}")
    if args.prove:
        candidate = git(ROOT, "cat-file", "blob", f"{resolve(ROOT, args.prove)}:{RULES}")
    else:
        candidate = (ROOT / RULES).read_bytes()
    label = args.prove or "working tree"
    if candidate != original:
        sys.exit(f"{label}: {RULES} differs from ChargingWallet {source}:shared/{RULES}.")
    print(f"ok: {label} matches ChargingWallet {source} on origin/main ({tip})")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Git failed in {exc.cmd[2]}: {exc.stderr.decode(errors='replace').strip()}")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
