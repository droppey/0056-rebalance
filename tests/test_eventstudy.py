import numpy as np
import pandas as pd
import pytest

from study import eventstudy as es

nan = float("nan")


def test_windows_positions():
    e = pd.Series({"ia": 10, "ic": 20})
    assert es.WINDOWS["pre"](e) == (5, 9) and es.WINDOWS["a0"](e) == (10, 10)
    assert es.WINDOWS["gap"](e) == (11, 19) and es.WINDOWS["transition"](e) == (20, 24)
    assert es.WINDOWS["after"](e) == (25, 44)


def test_event_car_averages_stocks_and_drops_incomplete_ones():
    ar = pd.DataFrame({"a": [0.01, 0.02, 0.03], "b": [0.0, -0.01, 0.0], "c": [nan, 0.5, 0.5]})
    assert es.stock_cars(ar, 1, 2, ["a", "b", "c", "zz"]).to_dict() == pytest.approx({"a": 0.05, "b": -0.01, "c": 1.0})
    assert es.event_car(ar, 0, 2, ["a", "b", "c"]) == pytest.approx((0.06 - 0.01) / 2)


def test_window_past_the_data_is_an_error():
    with pytest.raises(ValueError):
        es.stock_cars(pd.DataFrame({"a": [0.0]}), 0, 1, ["a"])


def test_allowed_days_keep_away_from_change_days():
    ok = es.allowed_days(100, [50])
    assert ok[19] and not ok[20] and not ok[80] and ok[81]


def test_placebo_pool_uses_only_windows_on_allowed_days():
    ar = pd.DataFrame({"a": np.arange(10, dtype=float)})
    ok = np.array([True] * 5 + [False] + [True] * 4)
    assert es.placebo_pool(ar, ["a"], 2, ok).tolist() == [1, 3, 5, 7, 13, 15, 17]


def test_ttest_interval_excludes_zero_exactly_when_p_below_005():
    rng = np.random.default_rng(4)
    for _ in range(200):
        r = es.ttest(rng.normal(0.01, 0.03, 13))
        assert (r["p"] < 0.05) == (r["ci_low"] > 0 or r["ci_high"] < 0)


def test_ttest_false_positive_rate_near_five_percent():
    rng = np.random.default_rng(1)
    hits = np.mean([es.ttest(rng.normal(0, 0.03, 13))["p"] < 0.05 for _ in range(2000)])
    assert 0.03 < hits < 0.07


def test_placebo_finds_a_planted_effect_and_not_a_null():
    rng = np.random.default_rng(2)
    pools = [rng.normal(0, 0.02, 500) for _ in range(13)]
    assert es.placebo_p([0.03] * 13, pools) < 0.01
    assert es.placebo_p([0.0] * 13, pools) > 0.5


def test_cluster_ols_recovers_slope_and_matches_ols_point_estimate():
    rng = np.random.default_rng(3)
    g = np.repeat(np.arange(13), 6)
    x = rng.uniform(0, 2, len(g))
    y = 0.01 + 0.02 * x + rng.normal(0, 0.005, 13)[g] + rng.normal(0, 0.01, len(g))
    r = es.cluster_ols(y, x, g)
    assert r["b"] == pytest.approx(np.polyfit(x, y, 1)[0])
    assert r["p"] < 0.01 and r["clusters"] == 13
