"""Run the whole study: events.csv → returns → event study → site/data.js → paper (`run.py paper`: only the PDF)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import typst

from study import eventstudy as es
from study import events, export, figures, holdings, prices
from study.config import (BUY_DONE, DATA_END, EVENTS_CSV, OTHER_ETF_DAYS, PAPER, PDF, PDF_TIMESTAMP, POST_HI, PRE,
                          RESULTS_JSON, ROOT, SEED, TRANSITION)

OUT = ROOT / "site" / "data.js"
SIDES = ("added", "removed")
SAMPLES = ("main", "early")
METHOD_CHANGE = "0056_2022-12-02"  # new selection rules, 26 names added at once


def sample(ev: pd.DataFrame, name: str) -> pd.DataFrame:
    return ev[ev.main] if name == "main" else ev[~ev.main]


def era(ok: np.ndarray, ev: pd.DataFrame) -> np.ndarray:
    """ok, limited to the span of the sample's own event windows: placebo windows come from the same years."""
    k = np.arange(len(ok))
    return ok & (k >= ev.ia.min() - PRE) & (k <= ev.ic.max() + POST_HI)


def tests(ar, ev, ok) -> dict:
    out = {}
    seed = SEED
    for s in SAMPLES:
        span = era(ok, sample(ev, s))
        for side in SIDES:
            sub = sample(ev, s)
            sub = sub[sub[side].map(len) > 0]
            for w, f in es.WINDOWS.items():
                vals, pools = [], []
                for e in sub.itertuples():
                    i0, i1 = f(e)
                    cars = es.stock_cars(ar, i0, i1, getattr(e, side))
                    vals.append(float(cars.mean()) if len(cars) else float("nan"))
                    pools.append(es.placebo_pool(ar, cars.index.tolist(), i1 - i0 + 1, span) if len(cars) else np.array([]))
                seed += 1  # every test its own draws
                out.setdefault(s, {}).setdefault(side, {})[w] = es.ttest(vals) | {"placebo_p": es.placebo_p(vals, pools, seed=seed)}
    return out


def robust(ar, ev, other) -> dict:
    sub = ev[ev.main & (ev.added.map(len) > 0)]
    out = {}
    for w, f in es.WINDOWS.items():
        ex_method = [es.event_car(ar, *f(e), e.added) for e in sub.itertuples() if e.event_id != METHOD_CHANGE]
        ex_other = [es.event_car(ar, *f(e), [s for s in e.added
                                            if not any(abs(c - e.ic) <= OTHER_ETF_DAYS for c in other.get(s, []))])
                    for e in sub.itertuples()]
        stocks = pd.concat([es.stock_cars(ar, *f(e), e.added) for e in sub.itertuples()])
        out[w] = {"ex_method_change": es.ttest(ex_method), "ex_other_etf": es.ttest(ex_other),
                  "stock_level": {"mean": stocks.mean(), "median": stocks.median(), "n": len(stocks),
                                  "share_positive": (stocks > 0).mean()}}
    out["ex_other_etf_dropped"] = int(sum(
        sum(any(abs(c - e.ic) <= OTHER_ETF_DAYS for c in other.get(s, [])) for s in e.added) for e in sub.itertuples()))
    return out


def paths(ar, ev, side) -> dict:
    sub = ev[ev.main & (ev[side].map(len) > 0)]
    k = int((sub.ic - sub.ia).min()) - 1  # the left panel stops at C−1 of the shortest gap, never reaching any C
    seg_a, seg_c = [], []
    for e in sub.itertuples():
        start = e.ia - PRE
        full = es.stock_cars(ar, start, e.ic + POST_HI, getattr(e, side)).index.tolist()
        cum = ar.iloc[start:e.ic + POST_HI + 1][full].cumsum().mean(axis=1).to_numpy()
        seg_a.append(cum[:PRE + k + 1])
        seg_c.append(cum[e.ic - 1 - start:])  # from C−1, so the buying window's first move shows
    return {"a_offsets": list(range(-PRE, k + 1)), "a": np.mean(seg_a, axis=0).tolist(),
            "c_offsets": list(range(-1, POST_HI + 1)), "c": np.mean(seg_c, axis=0).tolist()}


def pressure(ar, ev, days, closes, turnover) -> tuple[dict, list[dict]]:
    rows = []
    for e in ev[ev.main & (ev.added.map(len) > 0)].itertuples():
        before = holdings.holdings_at(days[e.ic - 1], days[e.ic])
        after = holdings.holdings_at(days[e.ic + BUY_DONE], days[e.ic + BUY_DONE + 1])
        cars = es.stock_cars(ar, e.ia + 1, e.ic + TRANSITION - 1, e.added)
        for s in e.added:
            adv = turnover[s].iloc[e.ia - 20:e.ia].mean()
            value = holdings.shares_bought(before, after, s) * closes[s].iloc[e.ic]
            rows.append({"event_id": e.event_id, "date": f"{e.c:%Y-%m}", "stock": s, "buy_value": value, "adv": adv,
                         "pressure": value / adv, "car": cars.get(s, np.nan)})
    df = pd.DataFrame(rows)
    ok = df.dropna(subset=["pressure", "car"])
    return es.cluster_ols(ok.car, ok.pressure, ok.event_id) | {"dropped": len(df) - len(ok)}, rows


def main() -> None:
    rows = events.load(EVENTS_CSV)
    days = prices.trading_days()
    ev = events.build_events(rows, days)
    ids = sorted({s for col in SIDES for lst in ev[col] for s in lst})
    stock_ret, mkt = prices.load_stock_returns(ids, days), prices.load_market_returns(days)
    ar = es.abnormal_returns(stock_ret, mkt)
    ok = es.allowed_days(len(days), ev.ic)
    price_rows = {i: prices.net.finmind("TaiwanStockPrice", i, prices.DATA_START, DATA_END) for i in ids}
    closes, turnover = prices.closes_frame(price_rows, days), prices.turnover_frame(ids, days)
    names = rows.drop_duplicates("stock_id", keep="last").set_index("stock_id").stock_name.to_dict()  # current name

    summary = tests(ar, ev, ok)
    press, press_rows = pressure(ar, ev, days, closes, turnover)
    by_stock = {(r["event_id"], r["stock"]): r for r in press_rows}
    event_rows = []
    for e in ev.itertuples():
        row = {"id": e.event_id, "a": f"{e.a:%Y-%m-%d}", "c": f"{e.c:%Y-%m-%d}", "main": e.main,
               "gap_days": int(e.ic - e.ia)}
        for side in SIDES:
            members = getattr(e, side)
            row[side] = {w: es.event_car(ar, *f(e), members) if members else None for w, f in es.WINDOWS.items()}
            row[side + "_stocks"] = [{"id": s, "name": names.get(s, s),
                                      **{w: es.stock_cars(ar, *f(e), [s]).get(s) for w, f in es.WINDOWS.items()},
                                      "pressure": by_stock.get((e.event_id, s), {}).get("pressure")}
                                     for s in members]
        event_rows.append(row)

    main_added = ev[ev.main & (ev.added.map(len) > 0)]
    payload = {
        "data_through": DATA_END,
        "meta": {"n_main": len(main_added), "n_main_added": int(main_added.added.map(len).sum()),
                 "n_early": int((~ev.main & (ev.added.map(len) > 0)).sum()),
                 "first_main": f"{main_added.a.min():%Y-%m-%d}", "last_main": f"{main_added.c.max():%Y-%m-%d}"},
        "summary": summary, "robust": robust(ar, ev, events.other_etf_adds(rows, days)),
        "paths": {side: paths(ar, ev, side) for side in SIDES}, "pressure": press | {"points": [{k: r[k] for k in ("date", "stock", "pressure", "car")} for r in press_rows
                                         if not (np.isnan(r["car"]) or np.isnan(r["pressure"]))]},
        "names": names, "events": event_rows,
    }
    clean = export.clean(payload)
    export.write_data_js(clean, OUT)
    export.write_json(clean, RESULTS_JSON)
    figures.draw_all(clean, PAPER)

    for s in SAMPLES:
        for side in SIDES:
            for w in es.WINDOWS:
                r = summary[s][side][w]
                print(f"{s:<5} {side:<7} {w:<10} 平均 {r['mean']:+.3%}  t p={r['p']:.3f}  "
                      f"安慰劑 p={r['placebo_p']:.3f}  n={r['n']}")
    print(f"買盤壓力 b={press['b']:+.4f} p={press['p']:.3f} n={press['n']}")
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}")


def paper(output: Path = PDF) -> None:
    # Typst's bundled fonts only and a fixed timestamp, so the same results give the same PDF bytes anywhere.
    typst.compile(str(PAPER / "main.typ"), output=str(output), root=str(ROOT),
                  timestamp=PDF_TIMESTAMP, ignore_system_fonts=True)
    print(f"wrote {output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else output}")


if __name__ == "__main__":
    if sys.argv[1:] != ["paper"]:
        main()
    paper()
