"""Synthetic sample for the website demo (NOT official data; raw CPBL data is not redistributed)."""
import numpy as np, pandas as pd

rng = np.random.default_rng(7)
teams = {"中信兄弟": "洲際", "統一7-ELEVEn獅": "台南", "樂天桃猿": "樂天桃園",
         "富邦悍將": "新莊", "味全龍": "天母", "台鋼雄鷹": "澄清湖"}
cap = {"洲際": 20000, "台南": 11000, "樂天桃園": 20000, "新莊": 12500, "天母": 10000, "澄清湖": 20000, "大巨蛋": 40000}
base = {"中信兄弟": 9000, "統一7-ELEVEn獅": 6500, "樂天桃猿": 6500, "富邦悍將": 5000, "味全龍": 5500, "台鋼雄鷹": 6500}
rows = []
for d in pd.date_range("2026-03-28", "2026-10-05"):
    for _ in range(rng.integers(0, 3) if d.dayofweek else 0):  # no Monday games
        home, away = rng.choice(list(teams), 2, replace=False)
        venue = "大巨蛋" if rng.random() < .15 else teams[home]
        night = d.dayofweek < 5 or rng.random() < .5
        rain = float(rng.choice([0, 0, 0, rng.gamma(1.5, 8)]))
        demand = base[home] * (1.8 if d.dayofweek >= 5 else 1) * (2.5 if venue == "大巨蛋" else 1) \
                 * (1.25 if away == "中信兄弟" else 1) * (.8 if rain > 10 else 1) * rng.lognormal(0, .25)
        att = int(min(demand, cap[venue]))
        rows.append({"date": f"{d:%Y-%m-%d}", "venue": venue, "home": home, "away": away, "attendance": att,
                     "day_night": "N" if night else "D", "rain_mm": round(rain, 1),
                     "temp_max": round(float(rng.normal(31, 2.5)), 1), "home_win_pct": round(float(rng.uniform(.38, .62)), 3),
                     "holiday": "", "is_full": int(att >= cap[venue]), "status": 3})
rows[5]["attendance"] = 0; rows[5]["status"] = 6  # demo: a postponed game shows up in the checks
pd.DataFrame(rows).to_csv("docs/sample.csv", index=False, encoding="utf-8")
print(len(rows), "rows -> docs/sample.csv")
