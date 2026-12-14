---
name: parse-box-score
description: 擷取並解析中職官網（cpbl.com.tw）單場 box score，取出觀眾人數、球場、對戰、日夜場、額滿旗標等欄位。用在新增場次、查證抽樣、或官網改版後修正解析時。
---

# 解析一場中職 box score

## 何時用

- 要抓一場或一批例行賽的觀眾人數。
- 查證員抽樣核對：重新擷取某場，和 `data/games.csv` 逐欄比對。
- 官網改版導致 `scripts/scrape.py` 抓不到資料。

## 合規（每次都要遵守）

- 僅限學術用途；每次頁面載入間隔 ≥3 秒；不重新散布原始資料（只存 `data/raw/`，不進 git）。
- 用 Playwright 正常載入頁面，**只讀頁面自己發出的回應**；不要手動組表單、抽 `__RequestVerificationToken` 去打 API。

## 步驟

1. 網址：`https://www.cpbl.com.tw/box?year={年}&kindCode=A&gameSno={場次編號}`（A=例行賽）。
2. 載入時等待 URL 含 `/box/getlive` 的回應，取 JSON 的 `CurtGameDetailJson`（是字串，要再 `json.loads` 一次）。
   ```python
   with page.expect_response(lambda r: "/box/getlive" in r.url) as r:
       page.goto(url)
   d = json.loads(r.value.json()["CurtGameDetailJson"] or "null")
   ```
3. `d` 為 `None` 或 `d["GameSno"] != 場次編號` → 該編號不存在（連續 3 個即該季結束）。
4. 取下表欄位；丟掉 `XweData`（賽前文章，很大且用不到）。

| 原始欄位 | 輸出欄位 | 說明 |
|---|---|---|
| `Year`, `GameSno` | `year`, `game_sno` | 場次唯一鍵 |
| `GameDate[:10]` | `date` | 實際比賽日（延賽會是補賽日期） |
| `GameDateTimeS[11:16]` | `start_time` | 實際開賽時間 |
| `DayNight` | `day_night` | D=日場、N=夜場 |
| `FieldAbbe` | `venue` | 球場簡稱，如 大巨蛋、洲際 |
| `HomeTeamName` / `VisitingTeamName` | `home` / `away` | |
| `HomeTotalScore` / `VisitingTotalScore` | `home_score` / `away_score` | |
| `GameStatus` / `GameStatusChi` | `status` / `status_chi` | 3=比賽結束；其他為延賽、取消等 |
| `AudienceCnt` | `attendance` | 觀眾人數（頁面顯示的 `AudienceCntBackend` 相同） |
| `IsFull` | `is_full` | "1"=官方標記額滿 |
| `MultyGame` | `doubleheader` | Y=雙重賽 |
| `Briefing` | `briefing_head` | 賽後紀錄文字，追查異常值時看這裡 |

## 人工核對時看頁面哪裡

box 頁「比賽時間／觀眾人數」區塊的「觀眾」數字、頁首的球場、隊名與比分。

## 常見異常

- `attendance` 為 0 或空白：先看 `status_chi`（延賽、取消、保留）與 `Briefing`（閉門、雨天暫停）。
- 異常大：看 `Briefing` 是否有「刷新紀錄」字樣；大巨蛋開幕、明星選手登板屬正常高點。
