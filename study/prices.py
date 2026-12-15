"""Prices, dividend-adjusted returns and the market index."""
import json
from datetime import date

import pandas as pd

from study import net
from study.config import DATA_END, DATA_START, RAW

TWSE_DAY = "https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY?date={:%Y%m}01&stockNo={}&response=json"


def _series(rows: list[dict], field: str, days: pd.DatetimeIndex) -> pd.Series:
    s = pd.Series({pd.Timestamp(r["date"]): r[field] for r in rows}, dtype=float)
    return s.where(s > 0).reindex(days)


def trading_days() -> pd.DatetimeIndex:
    rows = net.finmind("TaiwanStockPrice", "TAIEX", DATA_START, DATA_END)
    return pd.DatetimeIndex(sorted({r["date"] for r in rows}))


def closes_frame(rows_by_id: dict[str, list[dict]], days: pd.DatetimeIndex) -> pd.DataFrame:
    return pd.DataFrame({sid: _series(rows, "close", days) for sid, rows in rows_by_id.items()}, index=days)


def after_price_frame(rows_by_id: dict[str, list[dict]], days: pd.DatetimeIndex) -> pd.DataFrame:
    cols = {}
    for sid, rows in rows_by_id.items():
        s = {}
        for r in rows:
            day = pd.Timestamp(r["date"])
            k = days.searchsorted(day)  # an ex-date the market was closed on (a typhoon day) counts on the next trading day
            if day < days[0] or k == len(days) or not r["after_price"] > 0:
                continue
            if days[k] in s:
                raise ValueError(f"{sid}: two ex-dates land on {days[k].date()}")
            s[days[k]] = float(r["after_price"])
        cols[sid] = pd.Series(s, dtype=float).reindex(days)
    return pd.DataFrame(cols, index=days)


def unexplained_moves(rows: list[dict], ex_days: set) -> list[pd.Timestamp]:
    """Days whose reference price (close - spread) is not the previous close and no ex-date record explains why."""
    traded = [r for r in rows if r["close"] > 0]
    return [pd.Timestamp(cur["date"]) for prev, cur in zip(traded, traded[1:])
            if round(cur["close"] - cur["spread"] - prev["close"], 2) != 0
            and pd.Timestamp(cur["date"]) not in ex_days]


def total_returns(closes: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    after = after.reindex_like(closes)  # a stock missing from `after` simply has no ex-dates
    r = closes.pct_change(fill_method=None).where(after.isna(), closes / after - 1)
    return r.where(closes.shift().notna())  # an ex-date after a day without a close stays unknown


def market_returns_from(price_rows: list[dict], tri_rows: list[dict], days: pd.DatetimeIndex) -> pd.Series:
    price = _series(price_rows, "close", days).pct_change(fill_method=None)
    tri = _series(tri_rows, "price", days).pct_change(fill_method=None)
    return tri.fillna(price).rename("market")


def load_stock_returns(ids: list[str], days: pd.DatetimeIndex) -> pd.DataFrame:
    price = {i: net.finmind("TaiwanStockPrice", i, DATA_START, DATA_END) for i in ids}
    divs = {i: _dividends(i) for i in ids}
    after = after_price_frame(divs, days)
    r = total_returns(closes_frame(price, days), after)
    for i in ids:  # FinMind's dividend table starts in 2003 and misses a few ex-dates: leave those days unknown
        r.loc[r.index.intersection(unexplained_moves(price[i], set(after[i].dropna().index))), i] = float("nan")
    return r


def _dividends(stock_id: str) -> list[dict]:
    try:
        return net.finmind("TaiwanStockDividendResult", stock_id, DATA_START, DATA_END)
    except RuntimeError as e:
        if "rows=0" not in str(e):
            raise
        return []  # no ex-date in the period; unexplained_moves still blanks any price jump


def turnover_frame(ids: list[str], days: pd.DatetimeIndex) -> pd.DataFrame:
    """Traded value in NT$ per day."""
    rows = {i: net.finmind("TaiwanStockPrice", i, DATA_START, DATA_END) for i in ids}
    return pd.DataFrame({i: _series(r, "Trading_money", days) for i, r in rows.items()}, index=days)


def load_market_returns(days: pd.DatetimeIndex) -> pd.Series:
    return market_returns_from(net.finmind("TaiwanStockPrice", "TAIEX", DATA_START, DATA_END),
                               net.finmind("TaiwanStockTotalReturnIndex", "TAIEX", DATA_START, DATA_END), days)


def twse_close(stock_id: str, day: date) -> float:
    cache = RAW / f"twse_{stock_id}_{day:%Y%m}.json"
    payload = json.loads(net.fetch_text(TWSE_DAY.format(day, stock_id), cache))
    if payload.get("stat") != "OK":
        cache.unlink(missing_ok=True)  # an error reply must not be read back as data next time
        raise RuntimeError(f"TWSE {stock_id} {day:%Y-%m}: {payload.get('stat')}")
    roc = f"{day.year - 1911}/{day:%m/%d}"
    for row in payload["data"]:
        if row[0] == roc:
            return float(row[6].replace(",", ""))
    raise ValueError(f"TWSE has no close for {stock_id} on {day}")
