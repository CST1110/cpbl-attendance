# 資料字典：`data/games.csv`

一列 = 一場例行賽（以 `year` + `game_sno` 唯一識別）。期間 2024–2026 例行賽。
真實資料只存本機，不在本 repo；`docs/sample.csv` 為同格式的**模擬資料**（只含網站需要的欄位）。

| 欄位 | 型別 | 來源 | 說明 / 單位 | 範例 |
|---|---|---|---|---|
| `year` | int | 官網 `Year` | 球季 | 2024 |
| `game_sno` | int | 官網 `GameSno` | 該季例行賽場次編號 | 1 |
| `date` | date | 官網 `GameDate` | 實際比賽日期（延賽為補賽日） | 2024-03-30 |
| `start_time` | HH:MM | 官網 `GameDateTimeS` | 實際開賽時間 | 17:07 |
| `day_night` | D/N | 官網 `DayNight` | 日場／夜場 | N |
| `venue` | text | 官網 `FieldAbbe` | 球場簡稱 | 大巨蛋 |
| `home` / `away` | text | 官網隊名 | 主隊／客隊 | 味全龍 |
| `home_score` / `away_score` | int | 官網 | 比分 | 3 |
| `status` | int | 官網 `GameStatus` | 3=比賽結束；其他=延賽、取消等，**分析只用 3** | 3 |
| `status_chi` | text | 官網 `GameStatusChi` | 狀態中文 | 比賽結束 |
| `attendance` | int | 官網 `AudienceCnt` | 觀眾人數（人） | 28618 |
| `is_full` | 0/1 | 官網 `IsFull` | 官方標記額滿；額滿場的人數只是需求下限 | 0 |
| `doubleheader` | Y/N | 官網 `MultyGame` | 是否雙重賽 | N |
| `duration` | HHMMSS | 官網 `GameDuringTime` | 比賽時間 | 025500 |
| `briefing_head` | text | 官網 `Briefing` 前 200 字 | 賽後紀錄，追查異常值用 | ◎大巨蛋球場 28618位… |
| `home_win_pct` / `away_win_pct` | 0–1 | 由比分自算 | **賽前**本季勝率（不含和局）；該隊本季已賽未滿 10 場為空白 | 0.532 |
| `weekday` | 0–6 | 由 `date` 計算 | 0=週一 … 6=週日 | 5 |
| `month` | 1–12 | 由 `date` 計算 | 月份 | 3 |
| `holiday` | text | 行政機關辦公日曆 | 假日名稱（週末為空或「星期六／日」以外的名稱） | 兒童節及民族掃墓節 |
| `is_off_day` | bool | 行政機關辦公日曆 | 當天是否放假（含週末、補假） | True |
| `matchup` | text | 由隊名計算 | 不分主客的對戰組合 | 味全龍 vs 樂天桃猿 |
| `station` | text | 對照表 | 球場最近的 CODiS 人工測站代碼 | 466920 |
| `rain_mm` | float | CODiS 日報 `Precipitation.Accumulation` | 當日累積雨量（mm），微量記為 0 | 5.5 |
| `temp_max` | float | CODiS 日報 `AirTemperature.Maximum` | 當日最高溫（°C） | 28.1 |

## 球場 → 測站對照

| 球場 | 測站 | 備註 |
|---|---|---|
| 大巨蛋、天母 | 466920 臺北 | 大巨蛋為室內，降雨影響應較小 |
| 新莊 | 466881 新北 | |
| 樂天桃園 | 467050 新屋 | 約 20 km |
| 洲際 | 467490 臺中 | |
| 台南 | 467410 臺南 | |
| 澄清湖、亞太主、屏東 | 467441 高雄 | 屏東約 20 km |
| 斗六 | 467290 古坑 | |
| 花蓮 | 466990 花蓮 | |
| 嘉義市 | 467480 嘉義 | |
| 台東 | 467660 臺東 | |
| 新竹 | 467571 新竹 | |
| 羅東 | 467080 宜蘭 | |

## 衍生分析變數（`scripts/analyze.py`）

| 變數 | 定義 |
|---|---|
| `is_holiday` | 平日（週一至週五）且為國定假日 |
| `rainy` | `rain_mm` ≥ 1 |
| 異常值 `flag` | 空白、0、或 > 該球場 Q3 + 3×IQR |

資料來源：中華職棒官網（版權屬中華職棒，僅學術使用）；中央氣象署 CODiS 氣候觀測資料查詢服務；政府行政機關辦公日曆表（ruyut/TaiwanCalendar 整理）。
