"""Raw box JSON + CODiS weather + holiday calendar -> data/games.csv (one row per game)."""
import json, urllib.request, urllib.parse
from pathlib import Path
import pandas as pd

DATA = Path("data")
CACHE = DATA / "cache"; CACHE.mkdir(parents=True, exist_ok=True)

# Venue -> nearest CWA manned station (CODiS). shortcut: one station per venue, a few are 15-25 km away.
STATION = {
    "大巨蛋": "466920", "天母": "466920", "新莊": "466881", "樂天桃園": "467050",
    "洲際": "467490", "台南": "467410", "澄清湖": "467441", "斗六": "467290",
    "花蓮": "466990", "嘉義市": "467480", "屏東": "467441", "台東": "467660",
    "新竹": "467571", "羅東": "467080", "亞太主": "467441",
}


def cached_json(name, fetch):
    f = CACHE / name
    if not f.exists():
        f.write_text(json.dumps(fetch(), ensure_ascii=False), encoding="utf-8")
    return json.loads(f.read_text(encoding="utf-8"))


def codis_month(stn, ym):
    start = pd.Timestamp(ym + "-01"); end = start + pd.offsets.MonthEnd(0)
    body = urllib.parse.urlencode({
        "date": f"{start:%Y-%m-%d}T00:00:00.000+08:00", "type": "report_month", "stn_ID": stn,
        "stn_type": "cwb", "start": f"{start:%Y-%m-%d}T00:00:00", "end": f"{end:%Y-%m-%d}T00:00:00",
    }).encode()
    with urllib.request.urlopen("https://codis.cwa.gov.tw/api/station", body, timeout=60) as r:
        return json.load(r)


def holidays(year):
    url = f"https://cdn.jsdelivr.net/gh/ruyut/TaiwanCalendar/data/{year}.json"
    return cached_json(f"cal_{year}.json", lambda: json.load(urllib.request.urlopen(url, timeout=60)))


def load_games():
    rows = []
    for f in sorted((DATA / "raw").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        rows.append({
            "year": int(d["Year"]), "game_sno": d["GameSno"], "date": d["GameDate"][:10],
            "start_time": (d.get("GameDateTimeS") or d.get("PreExeDate") or "")[11:16],
            "day_night": d.get("DayNight"), "venue": d["FieldAbbe"],
            "home": d["HomeTeamName"], "away": d["VisitingTeamName"],
            "home_score": d.get("HomeTotalScore"), "away_score": d.get("VisitingTotalScore"),
            "status": d.get("GameStatus"), "status_chi": d.get("GameStatusChi"),
            "attendance": d.get("AudienceCnt"), "is_full": d.get("IsFull"),
            "doubleheader": d.get("MultyGame"), "duration": d.get("GameDuringTime"),
            "briefing_head": (d.get("Briefing") or "")[:200].replace("\n", " "),
        })
    return pd.DataFrame(rows)


def add_records(g):
    """Pre-game season win% for home and away, from chronological finished games."""
    g = g.sort_values(["date", "start_time", "game_sno"]).reset_index(drop=True)
    rec, hw, aw = {}, [], []
    for r in g.itertuples():
        key = lambda t: (r.year, t)
        for team, out in ((r.home, hw), (r.away, aw)):
            w, l = rec.get(key(team), (0, 0))
            out.append(w / (w + l) if w + l >= 10 else None)  # need 10+ games for a stable %
        if r.status == 3 and r.home_score != r.away_score:
            hwin = r.home_score > r.away_score
            for team, won in ((r.home, hwin), (r.away, not hwin)):
                w, l = rec.get(key(team), (0, 0)); rec[key(team)] = (w + won, l + (not won))
    g["home_win_pct"], g["away_win_pct"] = hw, aw
    return g


def add_weather(g):
    rows = []
    for stn in sorted({STATION[v] for v in g.venue if v in STATION}):
        for ym in sorted({d[:7] for d, v in zip(g.date, g.venue) if STATION.get(v) == stn}):
            for s in cached_json(f"codis_{stn}_{ym}.json", lambda: codis_month(stn, ym))["data"]:
                for x in s["dts"]:
                    p = (x.get("Precipitation") or {}).get("Accumulation")
                    rows.append({"station": stn, "date": x["DataDate"][:10],
                                 "rain_mm": max(p, 0) if isinstance(p, (int, float)) else None,  # negative = trace
                                 "temp_max": (x.get("AirTemperature") or {}).get("Maximum")})
    g["station"] = g.venue.map(STATION)
    return g.merge(pd.DataFrame(rows), on=["station", "date"], how="left")


def main():
    g = load_games()
    unmapped = set(g.venue) - set(STATION)
    assert not unmapped, f"add these venues to STATION: {unmapped}"
    g = add_records(g)
    cal = {c["date"]: c for y in g.year.unique() for c in holidays(int(y))}
    dt = pd.to_datetime(g.date)
    g["weekday"] = dt.dt.dayofweek  # 0=Mon
    g["month"] = dt.dt.month
    g["holiday"] = [cal.get(d.replace("-", ""), {}).get("description", "") for d in g.date]
    g["is_off_day"] = [cal.get(d.replace("-", ""), {}).get("isHoliday", False) for d in g.date]
    g["matchup"] = [" vs ".join(sorted(p)) for p in zip(g.home, g.away)]
    g = add_weather(g)
    g.to_csv(DATA / "games.csv", index=False, encoding="utf-8-sig")
    print(len(g), "games ->", DATA / "games.csv")


if __name__ == "__main__":
    main()
