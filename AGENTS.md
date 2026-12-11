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

**Why.** Five commits edited operators and left `version` unchanged, so clients that key off `version` never fetched them: `ed9516d` and `f522cba` (7 to 7), `7b8951c` and `5a29215` (14 to 14), `caa24ef` (24 to 24, author `站點目錄更新`). The workflow still runs those SHAs and expects failure, and expects `111e02a` to pass.

**Fix.** In the commit that changes `operators`, set `version` to an integer greater than the parent catalog's `version`. Re-run `python3 scripts/check_catalog_version.py`. Leave the script and the pinned SHAs alone.

## `updatedAt` is a calendar day

**What.** `scripts/check_catalog_updated_at.py`, run by `.github/workflows/catalog-updated-at.yml` on the same triggers (pull request, and push to `main`). On each commit in that range, `updatedAt` must match `YYYY-MM-DD` and be a real calendar day (`datetime.date.fromisoformat`).

**Why.** Two syncs stored an ISO timestamp. `f6a30fb` is `2026-10-13T01:25:17Z`. `f8ed23a` is `2026-10-15T01:27:25Z`. Other published catalogs use a day. The workflow still expects those two SHAs to fail, and `111e02a` to pass.

**Fix.** Set `updatedAt` to a real day, for example `2026-10-13`. Re-run `python3 scripts/check_catalog_updated_at.py`. Leave the script and the pinned SHAs alone.

## Open judgment calls

No check enforces these. Leave them unless Cheng Wei asks for a change.

- On `bmw`, the alias `BMW充電,蘭陽鎔德` looks like two names glued together. Leave the string.
- On `vw`, the alias `Volkswagen` is listed twice. Leave both.
- `operators` is not in `rank` order. The array climbs, then `home-charger` (rank 190) sits before `shuangyi-life` (63), `tw-intl-dev` (64), and `msi` (85). `other` is rank 199 at the end. Leave the array order.
- White-badge marks in `logos/src/marks.py` use background `#FFFFFF`: `icharging`, `starship`, `teld`, `star-charge`, `acon-eco`, `jinpower`. Their `brandColor` stays the accent (`#C11919`, `#2B6FE0`, `#19A3E0`, `#FFB300`, `#1E8FD0`, `#1E6FC8`).
- Apps cache a logo by URL. Replacing one means a new filename and a new `logoUrl`. `logos/src/render.py` says a changed mark gets a new filename: bump the suffix in `FILE` (the template is `{id}-badge.png`). Past publish: `d3c8e6b` replaced `logos/evoasis.png` with `logos/evoasis-badge.png` and pointed `logoUrl` at the new path. No workflow checks this.

## Checks are not GitHub-required

When this file was written, `main` had branch protection off and an empty required-status-check list. The two workflows still run. After you push, open the Actions run. A red job is fixed in the catalog (or in whatever the check printed), then re-run. If you think a check is wrong, tell Cheng Wei and leave the check unchanged.

## Related repos

`talk812/ChargingWallet` (the app this catalog feeds), `talk812/appMessages`, `talk812/kwhit-website`. Operator data stays in this repo.

## Maintenance

Maintained by samwise. When a check is added, update this file in the same PR.
