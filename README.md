# chargeOperators

台灣充電業者目錄（`ChargingOperators.json`），供 [ChargingWallet](https://github.com/talk812/ChargingWallet) App 遠端 OTA 更新。

## 資料流

1. **編輯目錄**：在此 repo 修改 `ChargingOperators.json`，遞增 `version` 與 `updatedAt`
2. **開 PR**：從 `main` 開分支提交，開 pull request。`main` 禁止直接 push。
3. **通過檢查並合併**：PR 必須通過必要檢查 `version-increases`，且分支須與 `main` 同步，再合併。
4. **App 下載**：合併後 App 透過 `raw.githubusercontent.com` 拉取更新，不需要同步到 App 內建副本。

規則見 [AGENTS.md](AGENTS.md)。

## Schema

與 `ChargeLog/Config/ChargingOperators.json` 相同：`version`、`updatedAt`、`operators[]`（`id`、`displayName`、`aliases`、`parser`、`rank` 等）。
