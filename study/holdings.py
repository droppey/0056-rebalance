"""0056's full holdings from Yuanta's PCF API (what its own site loads), used for the buying-pressure check."""
import json

import pandas as pd

from study import net
from study.config import RAW

PCF = ("https://etfapi.yuantaetfs.com/ectranslation/api/bridge?APIType=ETFAPI&CompanyName=YUANTAFUNDS"
       "&PageName=/tradeInfo/pcf/0056&DeviceId=null&FuncId=PCF/Daily&ticker=0056&date={:%Y%m%d}")


def parse(payload: dict) -> tuple[str, dict[str, float]]:
    """(holdings date YYYYMMDD, stock id -> shares). The PCF published on day D lists holdings at the close before D."""
    weights = (payload.get("FundWeights") or {}).get("StockWeights") or []
    return payload["PCF"]["trandate"], {w["code"]: float(w["qty"]) for w in weights}


def holdings_at(day: pd.Timestamp, next_day: pd.Timestamp) -> dict[str, float]:
    """Shares held at the close of `day`, from the PCF published on the next trading day."""
    cache = RAW / f"yuanta_pcf_0056_{next_day:%Y%m%d}.json"
    try:
        trandate, held = parse(json.loads(net.fetch_text(PCF.format(next_day), cache)))
    except (KeyError, TypeError, json.JSONDecodeError):
        cache.unlink(missing_ok=True)  # an error page must not be read back as data next time
        raise
    if trandate != f"{day:%Y%m%d}":
        raise ValueError(f"PCF of {next_day.date()} lists holdings of {trandate}, wanted {day.date()}")
    if not held:
        raise ValueError(f"PCF of {next_day.date()} has no stock holdings")
    return held


def shares_bought(before: dict[str, float], after: dict[str, float], stock: str) -> float:
    return after.get(stock, 0.0) - before.get(stock, 0.0)
