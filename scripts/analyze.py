"""data/games.csv -> figures/*.png, output/results.json, output/anomalies.csv"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from scipy import optimize, stats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "Microsoft JhengHei", "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150})
FIG, OUT = Path("figures"), Path("output")
FIG.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
WD = ["一", "二", "三", "四", "五", "六", "日"]
BLUE, GREY, ORANGE = "#2a6fb0", "#9aa5b1", "#d9822b"
GROUPS = {}  # chart title -> [{k, mean, n}], reused by the slide deck


def anomalies(g):
    q = g.groupby("venue").attendance.quantile([.25, .75]).unstack()
    hi = g.venue.map(q[.75] + 3 * (q[.75] - q[.25]))
    flag = np.select([g.attendance.isna(), g.attendance == 0, g.attendance > hi],
                     ["空白", "0", "異常大"], "")
    a = g[flag != ""].assign(flag=flag[flag != ""])
    a.to_csv(OUT / "anomalies.csv", index=False, encoding="utf-8-sig")
    return a


def bar(ax, s, n, title, color=BLUE):
    GROUPS[title] = [{"k": str(k), "mean": round(float(v)), "n": int(c)} for k, v, c in zip(s.index, s.values, n.values)]
    ax.bar(s.index.astype(str), s.values, color=color)
    for i, (v, k) in enumerate(zip(s.values, n.values)):
        ax.text(i, v, f"{v:,.0f}\n(n={k})", ha="center", va="bottom", fontsize=7)
    ax.set_title(title, fontsize=11); ax.set_ylabel("平均觀眾人數")
    ax.set_ylim(0, s.max() * 1.25)


def grouped(g, col, order=None):
    x = g.groupby(col).attendance.agg(["mean", "count"])
    return x.reindex(order) if order is not None else x.sort_values("mean", ascending=False)


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name); plt.close(fig)


def charts(g):
    x = grouped(g, "weekday", range(7)); x.index = [f"週{WD[i]}" for i in x.index]
    fig, ax = plt.subplots(figsize=(7, 3.6)); bar(ax, x["mean"], x["count"], "星期幾"); save(fig, "weekday.png")

    x = grouped(g, "day_night"); x.index = x.index.map({"D": "日場", "N": "夜場"})
    fig, ax = plt.subplots(figsize=(4, 3.6)); bar(ax, x["mean"], x["count"], "日場 vs 夜場"); save(fig, "daynight.png")

    x = grouped(g, "venue")
    fig, ax = plt.subplots(figsize=(8, 3.8)); bar(ax, x["mean"], x["count"], "球場"); ax.tick_params(axis="x", rotation=30); save(fig, "venue.png")

    x = grouped(g, "home")
    fig, ax = plt.subplots(figsize=(7, 3.6)); bar(ax, x["mean"], x["count"], "主場球隊"); ax.tick_params(axis="x", rotation=15); save(fig, "home.png")

    x = grouped(g, "away")
    fig, ax = plt.subplots(figsize=(7, 3.6)); bar(ax, x["mean"], x["count"], "客隊（對手）", GREY); ax.tick_params(axis="x", rotation=15); save(fig, "away.png")

    x = grouped(g, "month", sorted(g.month.unique())); x.index = [f"{m}月" for m in x.index]
    fig, ax = plt.subplots(figsize=(7, 3.6)); bar(ax, x["mean"], x["count"], "月份"); save(fig, "month.png")

    x = grouped(g, "year", sorted(g.year.unique()))
    fig, ax = plt.subplots(figsize=(4.5, 3.6)); bar(ax, x["mean"], x["count"], "球季"); save(fig, "year.png")

    day = np.select([g.holiday.fillna("").ne("") & g.weekday.lt(5), g.weekday.ge(5)], ["平日國定假日", "週末"], "一般平日")
    x = g.assign(day=day).pipe(grouped, "day", ["一般平日", "週末", "平日國定假日"])
    fig, ax = plt.subplots(figsize=(5, 3.6)); bar(ax, x["mean"], x["count"], "假日類型"); save(fig, "holiday.png")

    rain = pd.cut(g.rain_mm, [-.1, 0, 10, 1e4], labels=["無雨", "0–10 mm", ">10 mm"])
    x = g.assign(rain=rain).pipe(grouped, "rain", ["無雨", "0–10 mm", ">10 mm"])
    fig, ax = plt.subplots(figsize=(5, 3.6)); bar(ax, x["mean"], x["count"], "當日降雨量（CODiS）"); save(fig, "rain.png")

    t = pd.cut(g.temp_max, [0, 28, 32, 50], labels=["≤28°C", "28–32°C", ">32°C"])
    x = g.assign(t=t).pipe(grouped, "t", ["≤28°C", "28–32°C", ">32°C"])
    fig, ax = plt.subplots(figsize=(5, 3.6)); bar(ax, x["mean"], x["count"], "當日最高溫（CODiS）"); save(fig, "temp.png")

    w = pd.cut(g.home_win_pct, [0, .45, .55, 1], labels=["<.450", ".450–.550", ">.550"])
    x = g.assign(w=w).pipe(grouped, "w", ["<.450", ".450–.550", ">.550"])
    fig, ax = plt.subplots(figsize=(5, 3.6)); bar(ax, x["mean"], x["count"], "主隊賽前勝率"); save(fig, "winpct.png")

    x = grouped(g, "matchup")
    fig, ax = plt.subplots(figsize=(7, 5))
    GROUPS["對戰組合"] = [{"k": k, "mean": round(v), "n": int(c)} for k, v, c in zip(x.index, x["mean"], x["count"])]
    ax.barh(x.index[::-1], x["mean"][::-1], color=BLUE); ax.set_xlabel("平均觀眾人數"); ax.set_title("對戰組合", fontsize=11)
    save(fig, "matchup.png")


FORMULA = ("np.log(attendance) ~ C(weekday) + C(day_night) + C(month) + C(year) + C(venue)"
           " + C(home) + C(away) + is_holiday + rainy + temp_max + home_win10 + away_win10")


def tobit(model, censored):
    """Right-censored normal regression: censored rows mean true log-demand >= observed."""
    y, X = model.endog, model.exog
    def nll(p):
        b, s = p[:-1], np.exp(p[-1]); mu = X @ b
        return -(stats.norm.logpdf(y[~censored], mu[~censored], s).sum()
                 + stats.norm.logsf(y[censored], mu[censored], s).sum())
    ols = model.fit()
    p0 = np.r_[ols.params.values, np.log(np.sqrt(ols.scale))]
    r = optimize.minimize(nll, p0, method="L-BFGS-B", options={"maxiter": 50000, "maxfun": 500000})
    return pd.Series(r.x[:-1], index=ols.params.index), r


def effects(params, prefix):
    return {k.split("[T.")[1].rstrip("]") if "[T." in k else k: round(float(np.expm1(v)) * 100, 1)
            for k, v in params.items() if k.startswith(prefix)}


def gaps(avg):
    """(highest - lowest group mean) / overall mean, groups with n >= 10 only."""
    out = []
    for t, d in GROUPS.items():
        ok = [x for x in d if x["n"] >= 10]
        if len(ok) >= 2:
            hi, lo = max(ok, key=lambda x: x["mean"]), min(ok, key=lambda x: x["mean"])
            out.append({"factor": t, "gap_pct": round((hi["mean"] - lo["mean"]) / avg * 100), "hi": hi, "lo": lo})
    return sorted(out, key=lambda x: -x["gap_pct"])


def main():
    g = pd.read_csv("data/games.csv")
    a = anomalies(g)
    played = g[(g.status == 3) & (g.attendance > 0)].copy()
    played["is_holiday"] = (played.holiday.fillna("").ne("") & played.weekday.lt(5)).astype(int)
    played["rainy"] = (played.rain_mm >= 1).astype(int)
    charts(played)
    # shortcut: IsFull is set on only some sellouts (rarely in 2024), so also count games within 3% of the venue max,
    # counted only where that ceiling is hit 3+ times (a real cap, not one record game). Upgrade with official seat counts.
    near = played.attendance >= .97 * played.groupby("venue").attendance.transform("max")
    hits = near.groupby(played.venue).transform("sum")
    played["full"] = (played.is_full.astype(str) == "1") | (near & (hits >= 3))

    d = played.dropna(subset=["home_win_pct", "away_win_pct", "rain_mm", "temp_max"]).copy()
    d["home_win10"], d["away_win10"] = d.home_win_pct * 10, d.away_win_pct * 10  # effect per +0.100 win%
    model = smf.ols(FORMULA, d)
    ols = model.fit(cov_type="HC1")
    censored = d.loc[model.data.row_labels, "full"].values
    tb, r = tobit(model, censored)
    # hidden demand at capacity games: E[y* | y* >= observed] under the Tobit fit, back on the people scale
    mu, sig = model.exog[censored] @ tb.values, np.exp(r.x[-1])
    obs = model.endog[censored]
    z = (obs - mu) / sig
    latent = mu + sig * stats.norm.pdf(z) / stats.norm.sf(z)
    hidden = pd.DataFrame({"venue": d.loc[model.data.row_labels].venue.values[censored],
                           "observed": np.exp(obs), "demand": np.exp(latent)})  # conservative: no lognormal mean correction

    ci = np.expm1(ols.conf_int()) * 100
    coef = pd.DataFrame({"pct": np.expm1(ols.params) * 100, "lo": ci[0], "hi": ci[1], "p": ols.pvalues,
                         "tobit_pct": np.expm1(tb) * 100}).round(2)
    coef.to_csv(OUT / "regression.csv", encoding="utf-8-sig")

    # coefficient chart: % effect of each non-team, non-venue factor (one axis, CI whiskers)
    keep = [k for k in coef.index if k.startswith(("C(weekday)", "C(day_night)", "is_holiday", "rainy", "temp_max", "home_win10", "away_win10"))]
    c = coef.loc[keep]
    label = {**{f"C(weekday)[T.{i}]": f"週{WD[i]}（相對週一）" for i in range(1, 7)},
             "C(day_night)[T.N]": "夜場（相對日場）", "is_holiday": "平日國定假日", "rainy": "雨量 1mm 以上",
             "temp_max": "最高溫每 +1°C", "home_win10": "主隊勝率每 +0.100", "away_win10": "客隊勝率每 +0.100"}
    fig, ax = plt.subplots(figsize=(7, 4.2))
    yy = range(len(c))
    ax.errorbar(c.pct, yy, xerr=[c.pct - c.lo, c.hi - c.pct], fmt="o", color=BLUE, ecolor=GREY, capsize=3)
    ax.set_yticks(list(yy), [label.get(k, k) for k in c.index]); ax.axvline(0, color="black", lw=.8)
    ax.set_xlabel("對觀眾人數的影響（%，95% 信賴區間）"); ax.set_title("控制其他因素後的影響（迴歸）", fontsize=11)
    save(fig, "coef.png")

    # capacity / censoring
    cap = played.groupby("venue").agg(games=("attendance", "size"), max_att=("attendance", "max"),
                                      mean_att=("attendance", "mean"), full_games=("full", "sum"))
    cap["full_rate"] = (cap.full_games / cap.games * 100).round(1)
    cap = cap.sort_values("mean_att", ascending=False)
    cap.to_csv(OUT / "capacity.csv", encoding="utf-8-sig")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    v = cap[cap.full_games > 0]
    ax.bar(v.index, v.full_rate, color=ORANGE)
    for i, (rate, k, n) in enumerate(zip(v.full_rate, v.full_games, v.games)):
        ax.text(i, rate, f"{rate}%\n({k}/{n})", ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("接近容量上限的場次比例（%）"); ax.set_title("各球場「碰到天花板」的比例", fontsize=11)
    ax.set_ylim(0, max(v.full_rate.max(), 1) * 1.3 if len(v) else 1); save(fig, "capacity.png")

    wk = [k for k in coef.index if k.startswith("C(weekday)")]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    xs = np.arange(len(wk)); w = .38
    ax.bar(xs - w / 2, coef.loc[wk, "pct"], w, label="一般迴歸（把滿場人數當真實需求）", color=GREY)
    ax.bar(xs + w / 2, coef.loc[wk, "tobit_pct"], w, label="設限迴歸（滿場＝需求至少這麼多）", color=ORANGE)
    ax.set_xticks(xs, [f"週{WD[int(k[-2])]}" for k in wk]); ax.set_ylabel("相對週一的人數差異（%）")
    ax.legend(fontsize=8, frameon=False); ax.set_title("考慮容量上限後，熱門日的需求被低估多少", fontsize=11)
    save(fig, "censoring.png")

    res = {
        "n_scraped": int(len(g)), "n_played": int(len(played)), "n_model": int(ols.nobs),
        "seasons": sorted(int(y) for y in g.year.unique()),
        "status_counts": g.status_chi.value_counts().to_dict(),
        "mean_att": round(played.attendance.mean()), "median_att": round(played.attendance.median()),
        "r2": round(ols.rsquared, 3), "r2_no_venue_team": round(smf.ols(FORMULA.replace(" + C(venue)", "").replace(" + C(home) + C(away)", ""), d).fit().rsquared, 3),
        "full_games": int(played.full.sum()), "tobit_converged": bool(r.success),
        "weekday_mean": {f"週{WD[k]}": round(v) for k, v in played.groupby("weekday").attendance.mean().items()},
        "daynight_mean": {k: round(v) for k, v in played.groupby("day_night").attendance.mean().items()},
        "venue_mean": {k: round(v) for k, v in played.groupby("venue").attendance.mean().sort_values(ascending=False).items()},
        "home_mean": {k: round(v) for k, v in played.groupby("home").attendance.mean().sort_values(ascending=False).items()},
        "away_mean": {k: round(v) for k, v in played.groupby("away").attendance.mean().sort_values(ascending=False).items()},
        "year_mean": {int(k): round(v) for k, v in played.groupby("year").attendance.mean().items()},
        "effects_ols": {label.get(k, k): coef.loc[k, ["pct", "lo", "hi", "p", "tobit_pct"]].round(1).tolist() for k in keep},
        "away_effects": effects(ols.params, "C(away)"), "month_effects": effects(ols.params, "C(month)"),
        "capacity": cap.reset_index().to_dict("records"),
        "hidden_demand": {"games": len(hidden), "observed_mean": round(hidden.observed.mean()) if len(hidden) else None,
                          "demand_mean": round(hidden.demand.mean()) if len(hidden) else None,
                          "extra_pct": round((hidden.demand.sum() / hidden.observed.sum() - 1) * 100, 1) if len(hidden) else None,
                          "by_venue": hidden.groupby("venue")[["observed", "demand"]].mean().round().astype(int).reset_index().to_dict("records")},
        "full_weekend_share": round(float(played[played.full].weekday.ge(5).mean() * 100), 1) if played.full.any() else None,
        "groups": GROUPS, "factor_gaps": gaps(played.attendance.mean()),
        "anomalies": a.assign(flag=a.flag)[["year", "game_sno", "date", "venue", "home", "away", "status_chi", "attendance", "flag"]].to_dict("records"),
    }
    (OUT / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ["n_scraped", "n_played", "n_model", "mean_att", "r2", "r2_no_venue_team", "full_games", "tobit_converged"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
