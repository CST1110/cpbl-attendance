"""Fetch CPBL regular-season box details (academic use only, throttled, raw data not redistributed).

Usage: uv run python scripts/scrape.py 2024 2025 2026
Each game is cached to data/raw/{year}_{sno}.json, so re-runs resume.
"""
import json, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

RAW = Path("data/raw"); RAW.mkdir(parents=True, exist_ok=True)
DELAY = 3  # seconds between page loads


def fetch(page, year, sno):
    with page.expect_response(lambda r: "/box/getlive" in r.url, timeout=30000) as r:
        page.goto(f"https://www.cpbl.com.tw/box?year={year}&kindCode=A&gameSno={sno}", timeout=30000, wait_until="domcontentloaded")
    d = json.loads(r.value.json().get("CurtGameDetailJson") or "null")
    if d:
        d.pop("XweData", None)  # pre-game article text, not needed
    return d


def main(years):
    with sync_playwright() as p:
        page = p.chromium.launch().new_page()
        # skip images/fonts/css: less load on the site, attendance comes from the JSON response
        page.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "font", "stylesheet", "media") else r.continue_())
        for year in years:
            sno, misses = 1, 0
            while misses < 3:  # stop after 3 consecutive empty game numbers
                out = RAW / f"{year}_{sno}.json"
                if out.exists():
                    sno += 1; misses = 0; continue
                d = None
                for attempt in range(2):
                    try:
                        d = fetch(page, year, sno); break
                    except Exception as e:
                        print(year, sno, "retry", e, flush=True); time.sleep(10)
                time.sleep(DELAY)
                if not d or d.get("GameSno") != sno:
                    misses += 1; print(year, sno, "empty", flush=True)
                else:
                    misses = 0
                    out.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
                    print(year, sno, d.get("FieldAbbe"), d.get("AudienceCnt"), flush=True)
                sno += 1


if __name__ == "__main__":
    main([int(y) for y in sys.argv[1:]])
