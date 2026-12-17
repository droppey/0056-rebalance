"""Constants shared by the whole study."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
EVENTS_CSV = ROOT / "data" / "events.csv"

ETF = "0056"
DATA_START = "2007-06-01"   # 20 trading days of turnover before the first announcement
DATA_END = "2026-11-30"
MAIN_FROM = "2020-01-01"    # effective dates from here on are the main sample

PRE = 5           # 公告前: A-5 .. A-1
POST_LO, POST_HI = 5, 24    # 之後: C+5 .. C+24
TRANSITION = 5    # 買進期: C .. C+4 (元大 starts buying at C's close)
BUY_DONE = 7      # holdings at C+7 count as "after buying" (since 2024-12 it runs past C+5)
EXCLUDE_AROUND = 30   # placebo windows stay this many trading days away from every C
OTHER_ETF_DAYS = 10   # robustness: drop stocks another ETF adds within this many trading days of C
N_PLACEBO = 1000
SEED = 20261215

PAPER = ROOT / "paper"
RESULTS_JSON = ROOT / "results" / "results.json"
PDF = ROOT / "site" / "0056-rebalance.pdf"
PDF_TIMESTAMP = 1797465600    # 2026-12-17 00:00 UTC, so the PDF bytes do not change between runs
