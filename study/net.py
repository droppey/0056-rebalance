"""Downloads with a local cache, so a rerun never asks the same server twice."""
import json
import os
import ssl
import time
import urllib.parse
import urllib.request
from pathlib import Path

from study.config import RAW

FINMIND = "https://api.finmindtrade.com/api/v4/data"


def ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    # TW government certs (CBC, TWSE) lack a Subject Key Identifier; Python 3.13+ strict mode rejects them.
    ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def _download(url: str) -> bytes:
    time.sleep(1)  # be polite to free services
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60, context=ssl_context()) as r:
        return r.read()


def _write(cache: Path, data: bytes) -> None:
    cache.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_name(cache.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, cache)  # an interrupted write never leaves half a file behind


def fetch_text(url: str, cache: Path) -> str:
    if not cache.exists():
        _write(cache, _download(url))
    return cache.read_text(encoding="utf-8")


def finmind(dataset: str, data_id: str, start: str, end: str) -> list[dict]:
    cache = RAW / f"finmind_{dataset}_{data_id}_{start}_{end}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))["data"]
    query = urllib.parse.urlencode({"dataset": dataset, "data_id": data_id, "start_date": start, "end_date": end})
    body = _download(f"{FINMIND}?{query}")
    payload = json.loads(body)
    rows = payload.get("data") or []
    if payload.get("msg") != "success" or not rows:
        # Never cache this: a rate-limit reply would otherwise be read back as "no data" forever.
        raise RuntimeError(f"FinMind {dataset} {data_id}: msg={payload.get('msg')!r}, rows={len(rows)}")
    _write(cache, body)
    return rows
