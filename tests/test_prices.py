import pandas as pd
import pytest

from study import prices

D = pd.to_datetime(["2008-06-30", "2008-07-01", "2008-07-02", "2008-07-03"])
nan = float("nan")


def test_ex_dividend_day_uses_reference_price():  # 2882 在 2008-07-02 除息 2.5 元
    closes = pd.DataFrame({"2882": [63.0, 63.9, 61.4, 62.0]}, index=D)
    after = pd.DataFrame({"2882": [nan, nan, 61.4, nan]}, index=D)
    r = prices.total_returns(closes, after)
    assert r.loc["2008-07-02", "2882"] == pytest.approx(0.0)
    assert r.loc["2008-07-03", "2882"] == pytest.approx(62.0 / 61.4 - 1)


def test_ex_rights_day_uses_reference_price():  # 2008-07-30 除權：前一天 61.0、參考價 58.09、收盤 58.09
    days = pd.to_datetime(["2008-07-29", "2008-07-30"])
    closes = pd.DataFrame({"2882": [61.0, 58.09]}, index=days)
    after = pd.DataFrame({"2882": [nan, 58.09]}, index=days)
    assert prices.total_returns(closes, after).loc["2008-07-30", "2882"] == pytest.approx(0.0)


def test_gap_makes_two_returns_nan():
    closes = pd.DataFrame({"x": [10.0, nan, 11.0, 12.0]}, index=D)
    r = prices.total_returns(closes, closes * nan)
    assert r["x"].isna().tolist() == [True, True, True, False]


def test_closes_frame_drops_nonpositive_and_aligns_to_days():
    rows = {"x": [{"date": "2008-06-30", "close": 10.0}, {"date": "2008-07-02", "close": 0.0},
                  {"date": "2008-07-05", "close": 9.0}]}
    f = prices.closes_frame(rows, D)
    assert list(f.index) == list(D)
    assert f["x"].isna().tolist() == [False, True, True, True]


def test_ex_date_on_a_closed_day_moves_to_the_next_trading_day():  # 2012-08-02 蘇拉颱風休市
    days = pd.to_datetime(["2012-08-01", "2012-08-03"])
    f = prices.after_price_frame({"5880": [{"date": "2012-08-02", "after_price": 16.63}]}, days)
    assert f.loc["2012-08-03", "5880"] == 16.63 and pd.isna(f.loc["2012-08-01", "5880"])


def test_unexplained_reference_change_is_flagged_unless_it_is_an_ex_date():
    rows = [{"date": "2002-07-23", "close": 20.6, "spread": 0.5},
            {"date": "2002-07-24", "close": 18.2, "spread": 0.0},  # 參考價不是前一天收盤，也沒有除權息紀錄
            {"date": "2002-07-25", "close": 18.0, "spread": -0.2}]
    assert prices.unexplained_moves(rows, set()) == [pd.Timestamp("2002-07-24")]
    assert prices.unexplained_moves(rows, {pd.Timestamp("2002-07-24")}) == []


def test_market_returns_splice_price_then_total_return_index():
    days = pd.to_datetime(["2002-12-30", "2002-12-31", "2003-01-02", "2003-01-03"])
    price = [{"date": str(d.date()), "close": c} for d, c in zip(days, [100.0, 101.0, 102.0, 103.0])]
    tri = [{"date": "2003-01-02", "price": 200.0}, {"date": "2003-01-03", "price": 210.0}]
    m = prices.market_returns_from(price, tri, days)
    assert m.iloc[1] == pytest.approx(0.01)
    assert m.iloc[2] == pytest.approx(102 / 101 - 1)  # 含息指數第一天沒有前一天，用價格指數
    assert m.iloc[3] == pytest.approx(0.05)
