import pandas as pd
import pytest

from study import events

DAYS = pd.bdate_range("2021-06-01", "2021-07-30")  # 平日當交易日


def rows(**over):
    base = {"etf": "0056", "event_id": "e1", "announce_date": "2021-06-04", "change_after_close": "2021-06-18",
            "effective_date": "2021-06-21", "action": "納入", "stock_id": "2330"}
    return pd.DataFrame([base | over])


def test_positions_of_a_and_c():
    ev = events.build_events(rows(), DAYS).iloc[0]
    assert ev.a == pd.Timestamp("2021-06-04") and ev.c == pd.Timestamp("2021-06-18")
    assert ev.ic - ev.ia == 10 and ev.main and ev.added == ["2330"] and ev.removed == []


def test_announcement_on_a_holiday_counts_on_the_day_before():
    ev = events.build_events(rows(announce_date="2021-06-05"), DAYS).iloc[0]  # 星期六
    assert ev.a == pd.Timestamp("2021-06-04")


def test_missing_change_day_is_the_day_before_effective():
    ev = events.build_events(rows(change_after_close=float("nan")), DAYS).iloc[0]
    assert ev.c == pd.Timestamp("2021-06-18")


def test_missing_change_day_before_data_is_an_error():
    r = rows(change_after_close=float("nan"), effective_date="2021-06-01").iloc[0]
    with pytest.raises(ValueError):
        events.change_day(r, DAYS)


def test_change_day_on_a_holiday_moves_back():  # 2013-09-20 中秋調整放假
    ev = events.build_events(rows(change_after_close="2021-06-19"), DAYS).iloc[0]
    assert ev.c == pd.Timestamp("2021-06-18")


def test_not_yet_effective_and_other_etfs_are_dropped():
    r = pd.concat([rows(), rows(event_id="e2", effective_date="2021-08-20"), rows(etf="00919")])
    assert events.build_events(r, DAYS).event_id.tolist() == ["e1"]


def test_early_events_are_not_main():
    days = pd.bdate_range("2019-06-01", "2019-07-30")
    r = rows(announce_date="2019-06-06", change_after_close="2019-06-21", effective_date="2019-06-24")
    assert not events.build_events(r, days).iloc[0].main


def test_other_etf_adds():
    r = pd.concat([rows(), rows(etf="00919", change_after_close="2021-06-11"), rows(etf="00919", action="剔除")])
    assert events.other_etf_adds(r, DAYS) == {"2330": [DAYS.get_loc(pd.Timestamp("2021-06-11"))]}
