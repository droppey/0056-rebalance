import random

import pandas as pd
import pytest

from study import events, net, prices
from study.config import DATA_END, DATA_START, EVENTS_CSV


@pytest.mark.live
def test_finmind_matches_twse_on_event_days():
    """Sampled added stocks: FinMind's close on the change day C equals TWSE's."""
    rng = random.Random(20261215)
    days = prices.trading_days()
    ev = events.build_events(events.load(EVENTS_CSV), days)
    pairs = [(s, e.c) for e in ev[ev.main].itertuples() for s in e.added]
    checked = 0
    for sid, day in rng.sample(pairs, 6):
        rows = net.finmind("TaiwanStockPrice", sid, DATA_START, DATA_END)
        close = prices.closes_frame({sid: rows}, pd.DatetimeIndex([day])).iloc[0, 0]
        if pd.isna(close):
            continue
        assert close == pytest.approx(prices.twse_close(sid, day.date())), (sid, day.date())
        checked += 1
    assert checked > 0
