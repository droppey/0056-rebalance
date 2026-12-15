import ssl

import pytest

from study import net

ARGS = ("TaiwanStockPrice", "2882", "2007-06-01", "2026-11-30")


def test_fetch_text_uses_cache_without_network(tmp_path, monkeypatch):
    (tmp_path / "p.html").write_text("cached", encoding="utf-8")
    monkeypatch.setattr(net, "_download", lambda url: pytest.fail("network used"))
    assert net.fetch_text("https://x.invalid", tmp_path / "p.html") == "cached"


def test_fetch_text_downloads_once_then_caches(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(net, "_download", lambda url: calls.append(url) or "新".encode())
    cache = tmp_path / "sub" / "p.html"
    assert net.fetch_text("u", cache) == "新" and net.fetch_text("u", cache) == "新"
    assert calls == ["u"]


def test_finmind_error_is_not_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(net, "RAW", tmp_path)
    monkeypatch.setattr(net, "_download", lambda url: b'{"msg": "upper limit", "status": 402}')
    with pytest.raises(RuntimeError):
        net.finmind(*ARGS)
    assert list(tmp_path.iterdir()) == []


def test_finmind_empty_success_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(net, "RAW", tmp_path)
    monkeypatch.setattr(net, "_download", lambda url: b'{"msg": "success", "data": []}')
    with pytest.raises(RuntimeError):
        net.finmind(*ARGS)
    assert list(tmp_path.iterdir()) == []


def test_finmind_returns_rows_and_caches(tmp_path, monkeypatch):
    monkeypatch.setattr(net, "RAW", tmp_path)
    calls = []
    body = b'{"msg": "success", "data": [{"date": "2002-01-02"}]}'
    monkeypatch.setattr(net, "_download", lambda url: calls.append(url) or body)
    rows = net.finmind(*ARGS)
    assert rows == [{"date": "2002-01-02"}]
    assert net.finmind(*ARGS) == rows
    assert len(calls) == 1


def test_ssl_context_is_not_strict_but_verifies():
    ctx = net.ssl_context()
    assert not ctx.verify_flags & ssl.VERIFY_X509_STRICT
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
