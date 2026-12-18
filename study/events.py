"""0056 rebalances from data/events.csv, placed on the trading-day calendar."""
import pandas as pd

from study.config import ETF, MAIN_FROM


def load(path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, encoding="utf-8-sig")


def _prev_day(days: pd.DatetimeIndex, day) -> int:
    """Position of the last trading day on or before `day` (an after-close notice on a holiday counts then)."""
    k = days.searchsorted(pd.Timestamp(day), side="right") - 1
    if k < 0:
        raise ValueError(f"{day} is before the data")
    return int(k)


def change_day(row, days: pd.DatetimeIndex) -> int:
    """C: the last close before the index switches lists (a C on a market holiday, as on 2013-09-20, moves back).
    Missing C means the trading day before the effective date."""
    if isinstance(row.change_after_close, str):
        return _prev_day(days, row.change_after_close)
    k = int(days.searchsorted(pd.Timestamp(row.effective_date))) - 1
    if k < 0:
        raise ValueError(f"{row.effective_date} is before the data")
    return k


def build_events(rows: pd.DataFrame, days: pd.DatetimeIndex) -> pd.DataFrame:
    """One row per effective 0056 rebalance: ia (A), ic (C) as positions in `days`, plus the lists."""
    z = rows[(rows.etf == ETF) & rows.effective_date.notna() & (rows.effective_date <= f"{days[-1]:%Y-%m-%d}")]
    out = []
    for eid, g in z.groupby("event_id", sort=True):
        first = g.iloc[0]
        ia, ic = _prev_day(days, first.announce_date), change_day(first, days)
        if not ia < ic:
            raise ValueError(f"{eid}: announcement is not before the change day")
        out.append({"event_id": eid, "ia": ia, "ic": ic, "a": days[ia], "c": days[ic],
                    "main": first.effective_date >= MAIN_FROM,
                    "added": sorted(g.stock_id[g.action == "納入"]), "removed": sorted(g.stock_id[g.action == "剔除"])})
    return pd.DataFrame(out)


def other_etf_adds(rows: pd.DataFrame, days: pd.DatetimeIndex) -> dict[str, list[int]]:
    """Stock id -> positions of C for every addition by an ETF other than 0056 (robustness check)."""
    out: dict[str, list[int]] = {}
    for r in rows[(rows.etf != ETF) & (rows.action == "納入")].itertuples():
        if not isinstance(r.change_after_close, str) and not isinstance(r.effective_date, str):
            continue
        if (r.change_after_close if isinstance(r.change_after_close, str) else r.effective_date) > f"{days[-1]:%Y-%m-%d}":
            continue
        out.setdefault(r.stock_id, []).append(change_day(r, days))
    return out
