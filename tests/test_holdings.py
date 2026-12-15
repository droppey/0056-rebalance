import json

import pandas as pd
import pytest

from study import holdings

PAYLOAD = {"PCF": {"trandate": "20240619"},
           "FundWeights": {"StockWeights": [{"code": "2317", "qty": 100.0}, {"code": "2454", "qty": 5.0}]}}


def test_parse():
    assert holdings.parse(PAYLOAD) == ("20240619", {"2317": 100.0, "2454": 5.0})


def test_holdings_at_checks_the_date(monkeypatch, tmp_path):
    monkeypatch.setattr(holdings, "RAW", tmp_path)
    monkeypatch.setattr(holdings.net, "fetch_text", lambda url, cache: json.dumps(PAYLOAD))
    assert holdings.holdings_at(pd.Timestamp("2024-06-19"), pd.Timestamp("2024-06-20"))["2317"] == 100.0
    with pytest.raises(ValueError):
        holdings.holdings_at(pd.Timestamp("2024-06-18"), pd.Timestamp("2024-06-19"))


def test_shares_bought():
    assert holdings.shares_bought({"a": 10.0}, {"a": 25.0, "b": 7.0}, "b") == 7.0
    assert holdings.shares_bought({"a": 10.0}, {}, "a") == -10.0
