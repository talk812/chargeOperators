# AGENTS.md

Guardrails for the next agent in this repo. Checked against `scripts/`, `.github/workflows/`, `ChargingOperators.json`, `logos/src/`, and git history. This repo has no `CLAUDE.md` and no `.cursor/rules`; this file is the guardrail doc.

Pull `origin/main` before you branch.

## Purpose

`ChargingOperators.json` is the operator catalog the Kwhit/ChargeLog app downloads. README: the ChargingWallet app pulls it OTA from `raw.githubusercontent.com`. This file is the source of truth for operators.

Editors, from git history: the `站點目錄更新` bot (`站點目錄更新 <chengwei.lee+bot@users.noreply.github.com>`) and the owner directly (`william`).

Do not write operator data back into `talk812/ChargingWallet`. Catalog edits land here.

Shape of the file: a JSON object with integer `version`, `updatedAt`, `sourceNote`, and `operators[]`.

## `version` rises when `operators` change

**What.** `scripts/check_catalog_version.py`, run by `.github/workflows/catalog-version.yml` on every pull request and on every push to `main`. For each first-parent commit in `CATALOG_BASE..HEAD`, the script compares that commit's `operators` array with its parent's. A change means `version` must be an integer strictly greater than the parent's. Skipping integers is allowed (7 to 9 passes). The same integer fails (7 to 7). A JSON boolean fails (the script rejects `bool` because Python treats it as an `int`). Object key order is ignored; array order counts. An unchanged `operators` array may keep the same `version`. The app downloads a new catalog only when `version` increases, so a commit the app must see has to raise it. A later commit that raises `version` does not excuse an earlier commit in the same range that changed `operators` without raising it.

**Why.** Six commits edited operators and left `version` unchanged, so clients that key off `version` never fetched them: `ed9516d` and `f522cba` (7 to 7), `7b8951c` and `5a29215` (14 to 14), `caa24ef` (24 to 24, author `站點目錄更新`). The sixth miss, `9248319`, added CARDAY directly on main at v64 despite a failing push check. #5 (`33e37eda`) bumped to v65 so cached clients could fetch CARDAY. The workflow expects the first five misses to fail and `111e02a` to pass. Replay `9248319` manually (see below).

**Replay.** Run `python3 scripts/check_catalog_version.py --commit 9248319` (exit 1). Repeat with `e7ec1d16` (v64) and `33e37eda` (v65), each exit 0. The repair does not erase the earlier failure.

The same script also checks `parsing/notification-rules.json` and `vehicle/VehiclePaintMasks.json`. For each of those files, when a commit changes it and its parent already has it, the file's `version` must be an integer strictly greater than the parent's. Byte-identical content may keep its `version`. Adding the file for the first time passes. Removing it fails. Because `catalog-version.yml` already runs this script as the required `version-increases` check, a pull request that changes the published rules without raising their `version` is blocked without any workflow edit. This does not prove where the rules came from: matching the bytes and merged SHA against the private ChargingWallet repo stays a manual pre-release step (see below).

**Fix.** In the commit that changes `operators` or `vehicle/VehiclePaintMasks.json`, set that file's `version` to an integer greater than the parent's. For `parsing/notification-rules.json`, raise `version` in ChargingWallet `shared/parsing/notification-rules.json`, merge it there, and copy the merged file again; editing the version only here makes the file differ from the merged original, and the release check rejects it. If only the commit split is wrong, squash the commits. Re-run `python3 scripts/check_catalog_version.py`. Leave the script and the pinned SHAs alone.

## `updatedAt` is a calendar day

**What.** `scripts/check_catalog_updated_at.py`, run by `.github/workflows/catalog-updated-at.yml` on the same triggers (pull request, and push to `main`). On each commit in that range, `updatedAt` must match `YYYY-MM-DD` and be a real calendar day (`datetime.date.fromisoformat`).

**Why.** Two syncs stored an ISO timestamp. `f6a30fb` is `2026-10-13T01:25:17Z`. `f8ed23a` is `2026-10-15T01:27:25Z`. Other published catalogs use a day. The workflow still expects those two SHAs to fail, and `111e02a` to pass.

**Fix.** Set `updatedAt` to a real day, for example `2026-10-13`. Re-run `python3 scripts/check_catalog_updated_at.py`. Leave the script and the pinned SHAs alone.

## OTA releases under `parsing/` and `vehicle/`

Test in ChargingWallet first. Merge the source into ChargingWallet `main` before publishing here. Refresh the local ChargingWallet `origin/main` and this repo's own `origin/main` (`git fetch origin main` in both) before checking, because the version comparison reads this repo's `origin/main`. Record the merged SHA, source path, and old iOS and Android build numbers and test results in the release PR. Publish only byte-identical copies. For vehicle masks, compare with the complete OTA payload from that SHA and verify rendering and fallback on older clients. The bundled `ChargeLog/Config/VehiclePaintMasks.json` at `2aa31b2b` lacks the OTA envelope.

**Known exception, 2026-12-28.** `fc75cfb` published notification v2 from draft #487 (`50a347e8`, iOS unverified). ChargingWallet `2aa31b2b` still had v1 from #458 (`b039b00f`). Leave live v2 unchanged by owner decision. Downloading JSON cannot update a classifier or its stitching logic.

**Required before the next notification release.** Run ChargingWallet's `scripts/check_notification_rules.py` and both platforms' tests. Then run this manual check from chargeOperators and require exit 0 before publishing. It checks ancestry against the local remote-tracking ref and compares the working file with the committed original. It then compares the candidate with the published `origin/main:parsing/notification-rules.json` (or `--base-ref`): when the bytes differ, the candidate `version` must be a strictly greater integer, so copying the merged v1 over the live v2, or changing v2 without raising it to v3, fails. With `--prove SHA` the comparison uses that commit's parent, and a root commit without a parent counts as nothing published. A shallow chargeOperators clone, or a parent object missing from history, exits 2. Exit 1 is a real rejection (unmerged source, different bytes, version not increased). Exit 2 is a setup or Git error (missing clone, unknown SHA, unreadable history), so a replay that exits 2 proves nothing. Missing history or a missing clone blocks release. It stays outside ordinary PR and push CI.

```sh
python3 scripts/check_notification_rules_release.py --wallet-repo ../ChargingWallet --source-sha "$MERGED_SHA"
```

After committing the candidate in chargeOperators, check the committed bytes too and require exit 0:

```sh
python3 scripts/check_notification_rules_release.py --wallet-repo ../ChargingWallet --source-sha "$MERGED_SHA" --prove "$(git rev-parse HEAD)"
```

**Historical replay.** Both commands must exit 1, not 2, against the patrol snapshot. The first detects different bytes. The second rejects identical bytes from an unmerged draft. Ancestry follows the clone's current `origin/main`. There was no v1 publication here before `fc75cfb`.

```sh
python3 scripts/check_notification_rules_release.py --prove fc75cfb --source-sha 2aa31b2b
python3 scripts/check_notification_rules_release.py --prove fc75cfb --source-sha 50a347e8
```

**Old-client tests.** Replay the candidate with the v1 validator from `2aa31b2b` in a temporary directory. For `fc75cfb`, expect acceptance without skips or fallback. This only checks loading.

```bash
(
  set -euo pipefail
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  git -C ../ChargingWallet archive 2aa31b2b scripts/{guard_lib,check_notification_rules}.py | tar -x -C "$tmp"
  PYTHONPATH="$tmp/scripts" python3 -B - <<'PY'
from pathlib import Path
from check_notification_rules import evaluate_document
result = evaluate_document(Path("parsing/notification-rules.json").read_bytes(), 1)
print(result)
if result != {"result": "accept", "skipped": [], "fallbackSlots": []}:
    raise SystemExit(1)
PY
)
```

Also load the candidate via the OTA cache on both old platforms without upgrading their code. Replay the three inputs in ChargingWallet `shared/notifications/legacy-ota-cases.json` from #487 on both old platforms and on the new classifier, and attach the actual outcomes before release.

The table separates what the new classifier should do from what old clients are already known to do with the live v2 rules. Old clients keep their classifier and stitching code, so they do not produce the new-classifier results. For old clients, compare the recorded outcomes with the old-client baseline in `legacy-ota-cases.json`. Block publication on a regression from that baseline or on a difference Cheng Wei has not approved, not merely because an old client differs from the new classifier.

| Input | New classifier expected behavior | Old-client baseline with live v2 (`legacy-ota-cases.json`) |
| --- | --- | --- |
| `pure-ad`: 單筆滿20度送10點。活動詳情請見粉專 | Ignore the ad and open no charge. | `tier: ignore`, `kWh: 20` (the ad's 20 is kept even when ignored). |
| `bill-with-ad`: a finished-charge bill of 8.36 kWh and 58 TWD followed by 單筆滿20度送10點 | Retain the bill's 8.36 kWh and 58 TWD, excluding the promotion. | `tier: assist`, `cost: 58`, `kWh: 20` (the promotion's 20 replaces the bill's 8.36). |
| `ad-during-open-charge`: start notice, then 單筆滿20度送10點。活動詳情請見粉專 | Still ignored after stitching, no inherited location or closure of the open charge. | `tier: assist`, station inherited as 桃園名人堂花園大飯店, `kWh: 20`. |

## Open judgment calls

No check enforces these. Leave them unless Cheng Wei asks for a change.

- On `bmw`, the alias `BMW充電,蘭陽鎔德` looks like two names glued together. Leave the string.
- On `vw`, the alias `Volkswagen` is listed twice. Leave both.
- `operators` is not in `rank` order. The array climbs, then `home-charger` (rank 190) sits before `shuangyi-life` (63), `tw-intl-dev` (64), and `msi` (85). `other` is rank 199 at the end. Leave the array order.
- White-badge marks in `logos/src/marks.py` use background `#FFFFFF`: `icharging`, `starship`, `teld`, `star-charge`, `acon-eco`, `jinpower`. Their `brandColor` stays the accent (`#C11919`, `#2B6FE0`, `#19A3E0`, `#FFB300`, `#1E8FD0`, `#1E6FC8`).
- Apps cache a logo by URL. Replacing one means a new filename and a new `logoUrl`. `logos/src/render.py` says a changed mark gets a new filename: bump the suffix in `FILE` (the template is `{id}-badge.png`). Past publish: `d3c8e6b` replaced `logos/evoasis.png` with `logos/evoasis-badge.png` and pointed `logoUrl` at the new path. No workflow checks this.

## `main` requires a pull request and `version-increases`

Since 2026-12-28, branch protection on `main` requires a pull request and a passing `version-increases` check, and applies to admins too, so direct pushes to `main` are refused. Later on 2026-12-28, `version-increases` was also made strict ("require branches to be up to date before merging"), so a branch that is behind `main` cannot merge. This stops two pull requests that each bump to the same version from both landing with different content. `9248319` reached `main` by direct push while its push check was red. The historical list in `.github/workflows/catalog-version.yml` still lacks `9248319`: the gardening push was rejected because the token has no `workflow` scope. Replay it with `python3 scripts/check_catalog_version.py --commit 9248319`.

Before that date, `main` had branch protection off and an empty required-status-check list. The two workflows still run. After you push, open the Actions run. A red job is fixed in the catalog (or in whatever the check printed), then re-run. If you think a check is wrong, tell Cheng Wei and leave the check unchanged.

## Related repos

`talk812/ChargingWallet` (the app this catalog feeds), `talk812/appMessages`, `talk812/kwhit-website`. Operator data stays in this repo.

## Maintenance

Maintained by samwise. When a check is added, update this file in the same PR.
