import json
import re

from study.config import ROOT

HTML = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
JS = (ROOT / "site" / "data.js").read_text(encoding="utf-8")
DATA = json.loads(JS[JS.index("{"):JS.rindex("}") + 1])


def _headline():
    return re.search(r'<h1 class="headline">(.*?)</h1>', HTML, re.S).group(1)


def test_site_loads_data_without_fetch():
    assert '<script src="data.js"></script>' in HTML
    assert "fetch(" not in HTML and "XMLHttpRequest" not in HTML


def test_site_loads_no_external_resources():
    assert not re.search(r'<(script|img|link|iframe)[^>]+(src|href)="(https?:)?//', HTML)


def test_site_basics():
    assert '<html lang="zh-Hant">' in HTML and "prefers-color-scheme" in HTML and 'name="viewport"' in HTML


def test_site_states_required_limitations():
    for phrase in ["事件少", "不一定是 0056 推的", "收盤後", "只算 0056 自己", "不是投資建議"]:
        assert phrase in HTML


def test_headline_matches_data():
    s, head = DATA["summary"], _headline()
    main, early = s["main"]["added"], s["early"]["added"]
    assert f"{main['gap']['mean'] * 100:.1f}%" in head          # 先多漲 2.5%
    assert f"{-main['after']['mean'] * 100:.1f}%" in head       # 跌回 4.3%
    assert f"{main['gap']['n']} 次未達顯著" in head and f"{early['gap']['n']} 次則顯著" in head
    sig = lambda r: r["p"] < 0.05 and r["placebo_p"] < 0.05
    assert not sig(main["gap"]) and sig(early["gap"]) and sig(early["after"])
    assert DATA["pressure"]["p"] > 0.05  # 「跟 0056 要買多少無關」


def test_headline_font_covers_headline():
    fonts = ROOT / "site" / "fonts"
    assert (fonts / "headline.woff2").exists()
    covered = (fonts / "headline-chars.txt").read_text(encoding="utf-8")
    assert set(_headline()) <= set(covered), "rerun tools/headline_font.py after changing the headline"


def test_site_links_paper():
    assert 'href="0056-rebalance.pdf"' in HTML
    assert (ROOT / "site" / "0056-rebalance.pdf").stat().st_size > 50_000


def test_readme_matches_data():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    main, early = DATA["summary"]["main"]["added"], DATA["summary"]["early"]["added"]
    gap = main["gap"]
    assert f"{gap['mean'] * 100:.1f}%" in readme
    assert f"{-main['after']['mean'] * 100:.1f}%" in readme
    assert f"安慰劑檢定是 {gap['placebo_p']:.3f}" in readme
    assert f"t 檢定是 {gap['p']:.3f}" in readme
    assert f"{gap['n']} 次未達顯著" in readme and f"{early['gap']['n']} 次則顯著" in readme
