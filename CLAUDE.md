# CLAUDE.md — 中職觀眾人數分析

需求與範圍見 [PRD.md](PRD.md)，欄位定義見 [docs/data_dictionary.md](docs/data_dictionary.md)。

## 環境

- 用 uv 管理 Python；一律 `uv run ...` 執行。
- 第一次：`uv sync`、`uv run playwright install chromium`。
- 回覆使用繁體中文。

## 流程（依序）

```
uv run python scripts/scrape.py 2024 2025 2026   # 擷取，存 data/raw/{year}_{sno}.json，可續抓
uv run python scripts/build_dataset.py           # → data/games.csv（含 CODiS 天氣、假日、賽前勝率）
uv run python scripts/analyze.py                 # → figures/*.png、output/*.csv、output/results.json
uv run python scripts/make_sample.py             # → docs/sample.csv（網站用模擬資料）
```

網站在 `docs/`（GitHub Pages），本機預覽：`uv run python -m http.server 8765 -d docs`。

## 規則

- **合規**：官網資料版權屬中華職棒，只做學術用途。擷取每頁間隔 ≥3 秒，不得調快。
  `data/`、`output/` 不進 git，**不得把真實逐場資料放進 repo 或網站**；網站範例一律用 `make_sample.py` 的模擬資料。
- **擷取**：用 Playwright 正常載入 box 頁、讀頁面自己發出的 `/box/getlive` 回應；不要自己組表單或帶 token 打 API。解析方式見 Skill `parse-box-score`。
- **圖表**：不用雙 Y 軸；每張圖標註樣本數 n；人數軸從 0 開始。
- **查證**：改了擷取或解析邏輯，就重做「抽 10 場逐欄核對」（Subagent 查證員），結果寫到 `output/verification.md`。
- **異常值**：觀眾數 0、空白、異常大（> 該球場 Q3 + 3×IQR）要追到原因（延賽、取消、閉門、雙重賽、資料缺漏），不得直接刪除。
- **結論措辭**：只說「相關」，不說「造成」；每份結論都要附「不能回答什麼」。
- 新球場出現時，`build_dataset.py` 的 `STATION` 會報錯，補上最近的 CODiS 人工測站。
