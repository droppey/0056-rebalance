# 三篇英文 working paper 實作計畫

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal：** 1-2、1-1、1-3 三個 repo 各加一篇 5–7 頁的英文 Typst working paper，數字全部從 `results/results.json` 讀，PDF 跟網站一起發佈。

**Architecture：** `run.py` 原本產出的 payload 多寫一份 `results/results.json`；`study/figures.py` 用同一份 payload 畫 SVG；`run.py paper` 用 Python 的 `typst` 套件編出 `site/<repo 名>.pdf`。全部照 3-4（`Work/3-4-taylor-rule-taiwan`）的做法，要抄時以它為準：`run.py` 的 `paper()`、`study/figures.py` 的 `STYLE` 和 `_save`、`tests/test_paper.py`、`paper/main.typ` 開頭的格式函式。

**Tech Stack：** Python（uv）、pandas、scipy、matplotlib（新）、typst（新，PyPI 套件 `typst>=0.15.2`）、pytest。

**Spec：** `docs/superpowers/specs/2026-12-17-working-papers-design.md`（在 1-2 repo，commit 99daea6）。

## Global Constraints

- 三篇連著做，順序 1-2 → 1-1 → 1-3，中間不停；**不 push**，push 前要問使用者。
- 每個 repo 先開分支 `paper`，在分支上 commit。
- 新依賴只加 `typst>=0.15.2`、`matplotlib>=3.11.2`（`uv add`）。
- 論文英文；作者「Droppey」；5–7 頁（不含附錄）。章節：Abstract、Introduction、Background、Data、Method、Results、Robustness、Limitations、Conclusion、Appendix（逐次事件表）。
- 參考文獻 8–15 篇，每篇有 `url` 或 `doi`，而且要實際查證存在（網路搜尋或打開 DOI）；查不到的不放。
- 論文裡的結果數字不能手打：`main.typ` 只能 `json("/results/results.json")` 讀，`test_no_result_numbers_typed_by_hand` 擋住。
- PDF bytes 每次一樣：`ignore_system_fonts=True`，`PDF_TIMESTAMP = 1797465600`（2026-12-17 00:00 UTC）。
- `paper` 這一步和整個 `run.py` 要能離線跑（`data/raw` 快取）。
- `site/data.js` 不能變：加完 JSON 後重跑，`git diff site/data.js` 必須是空的（1-1 的檢定力是唯一新增，放 JSON 不放 data.js，見 Task 6）。
- 結論口徑跟已上線網站一樣：
  - 1-2：空檔（A+1 到 C−1）+2.5%、之後（C+5 到 C+24）−4.3%；2020 後 13 次不顯著（兩個 p 都要 < 0.05 才算顯著），2008–2019 年 24 次顯著；買盤壓力沒有關係。
  - 1-1：降息後 5 天（d0_4）壽險型比銀行型多落後 1.49%，不顯著。
  - 1-3：空單水位對下週報酬沒有預測力；照它做空每年 −6.7%，一直做多 +23.5%；5 日變化（次要，顯著）和「扣掉當年平均」（事後）兩個反向線索寫在 Results 正文，不能寫成「空單完全沒用」。
- 事前設定的引用：1-2 引用 56e8433（設計）和 21c1f82（窗口提前一天，跟分析程式在同一個 commit；寫成作者說明，並註明 git 無法證明）。1-1、1-3 引用各自 DESIGN.md 最早的 commit（`git log --reverse --format=%h -- DESIGN.md | head -1`）。
- 1-1 的 2887 除息日（2002-06-28）只在 Limitations 用文字寫成未查證的風險，不寫數字。
- 1-1 的檢定力：只報 MDE（80% 檢定力、雙尾 5%）和效果 1、2、3 個百分點時的檢定力；不報「觀察到的效果」的檢定力；標明是事後算的。

## Review Focus

1. **重跑後網站數字變了**：加 JSON 輸出時動到 payload 或 `clean()` 的順序，`data.js` 跟著變。→ 每個 repo 的 Task 1 有 `test_results_json_matches_data_js`，最後驗證步驟跑 `git diff --exit-code site/data.js`。
2. **結果改了但論文的字沒跟著改**（例如重抓資料後某個 p 跨過 0.05）：→ 每個 `main.typ` 用 `#assert` 守住每一句結論的方向和顯著與否，編譯就會失敗；`test_paper_compiles` 會抓到。
3. **論文在別台電腦編出不同 bytes**（系統字型、SVG 的隨機 id、CRLF）：→ `test_pdf_is_deterministic`；figures 用 3-4 的 `svg.hashsalt`、`metadata={"Date": None}`、換掉 `\r\n`。
4. **網站上的 PDF 連結壞掉**（檔名打錯、PDF 沒進 git）：→ `test_site_links_paper`。
5. **編造的文獻**：→ `test_every_reference_has_url_or_doi`，加上每篇查證的步驟和最後獨立審查。

---

## 1-2（`Work/1-2-dividend-etf-rebalance`，PDF 名 `0056-rebalance.pdf`）

### Task 1：結果 JSON、paper 步驟、能編譯的空論文

**Files：**
- Modify：`study/export.py`、`study/config.py`、`run.py`、`pyproject.toml`、`.gitignore`（如有需要）
- Create：`paper/main.typ`（只放標題和一句）、`results/results.json`（產出物，要 commit）
- Test：`tests/test_paper.py`

**Interfaces：**
- Produces：
  - `study.export.write_json(payload: dict, path: Path) -> None`：`json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=1)` 加結尾換行，UTF-8，LF。
  - `study.config`：`PAPER = ROOT / "paper"`、`RESULTS_JSON = ROOT / "results" / "results.json"`、`PDF = ROOT / "site" / "0056-rebalance.pdf"`、`PDF_TIMESTAMP = 1797465600`。
  - `run.paper(output: Path = PDF) -> None`：照 3-4 的 `paper()`。
  - `run.py` 指令：不帶參數 = `main()` 之後再 `paper()`；`python run.py paper` 只編 PDF。`main()` 在 `write_data_js` 後面接 `export.write_json(export.clean(payload), RESULTS_JSON)`。

- [ ] **Step 1：開分支、加依賴**：`git switch -c paper`；`uv add "typst>=0.15.2" "matplotlib>=3.11.2"`。
- [ ] **Step 2：寫失敗的測試**（`tests/test_paper.py`）：

```python
def test_results_json_matches_data_js():
    js = (ROOT / "site" / "data.js").read_text(encoding="utf-8")
    from_js = json.loads(js[js.index("{"):js.rstrip().rstrip(";").rindex("}") + 1])
    assert json.loads(RESULTS_JSON.read_text(encoding="utf-8")) == from_js

def test_paper_compiles(tmp_path):
    out = tmp_path / "paper.pdf"
    run.paper(out)
    assert out.read_bytes().startswith(b"%PDF")

def test_pdf_is_deterministic(tmp_path):
    a, b = tmp_path / "a.pdf", tmp_path / "b.pdf"
    run.paper(a); run.paper(b)
    assert a.read_bytes() == b.read_bytes()
```

- [ ] **Step 3：跑測試確認失敗**：`uv run pytest tests/test_paper.py -v` → FAIL（`results.json` 不存在／`run.paper` 沒定義）。
- [ ] **Step 4：實作** 上面 Interfaces 的四項，`paper/main.typ` 先只放 `#let r = json("/results/results.json")` 和標題。
- [ ] **Step 5：重跑全部**：`uv run python run.py`，然後 `git diff --exit-code site/data.js` → 沒有輸出；`uv run pytest -q -m "not live"`（若沒有 live marker 就照 repo 原本跑法）→ 全過。
- [ ] **Step 6：Commit**：`git add -- pyproject.toml uv.lock study/export.py study/config.py run.py paper/main.typ results/results.json site/0056-rebalance.pdf tests/test_paper.py`；`git commit -m "論文骨架：結果 JSON 和 paper 步驟"`。

### Task 2：論文的圖

**Files：** Create `study/figures.py`；Modify `run.py`；Test `tests/test_figures.py`

**Interfaces：**
- Consumes：`results.json` 的 `paths.added`（`a_offsets`、`a`、`c_offsets`、`c`）、`summary.{main,early}.added.<window>`（`mean`、`ci_low`、`ci_high`、`p`、`placebo_p`）、`pressure.points`。
- Produces：`study.figures.draw_all(res: dict, out_dir: Path) -> list[Path]`，寫出 `fig1_path.svg`（主要樣本納入股的平均 CAR 路徑，A 段和 C 段並排，標出 A、C）、`fig2_windows.svg`（五個窗口，兩個樣本期的平均和 95% CI 並排）、`fig3_pressure.svg`（買盤壓力 vs CAR 散佈）。`run.main()` 在 `write_json` 後呼叫 `figures.draw_all(clean_payload, PAPER)`。

- [ ] **Step 1：寫失敗的測試**：

```python
def test_draw_all_writes_three_svgs(tmp_path):
    files = figures.draw_all(_results(), tmp_path)
    assert [f.name for f in files] == ["fig1_path.svg", "fig2_windows.svg", "fig3_pressure.svg"]
    assert all(f.read_bytes().startswith(b"<?xml") for f in files)

def test_figures_are_deterministic(tmp_path):
    a = [f.read_bytes() for f in figures.draw_all(_results(), tmp_path / "a")]
    b = [f.read_bytes() for f in figures.draw_all(_results(), tmp_path / "b")]
    assert a == b and all(b"\r\n" not in x for x in a)
```

- [ ] **Step 2：確認失敗**：`uv run pytest tests/test_figures.py -v` → FAIL（沒有 `study.figures`）。
- [ ] **Step 3：實作**：`STYLE`、`_save` 照抄 3-4（`svg.hashsalt` 改成 `"0056-rebalance"`）；黑白印出也分得出（線型不同）。
- [ ] **Step 4：通過**：`uv run pytest tests/test_figures.py -v` → PASS；`uv run python run.py`，打開三張 SVG 目視檢查。
- [ ] **Step 5：Commit**：`git add -- study/figures.py run.py tests/test_figures.py paper/*.svg`；`git commit -m "論文的三張圖"`。

### Task 3：論文正文和參考文獻

**Files：** Modify `paper/main.typ`；Create `paper/refs.bib`；Test `tests/test_paper.py`

**Interfaces：**
- Consumes：Task 1 的 JSON、Task 2 的 SVG。格式函式（`fmt`、`sgn`、`pct`、`pe`、`nw`、`citet`）照抄 3-4 的 `main.typ` 開頭。
- Produces：`site/0056-rebalance.pdf`；`main.typ` 裡的 `<headline>` metadata：`#metadata((gap_sig: …, after_sig: …, early_gap_sig: …)) <headline>`，值是由 JSON 算出的 bool（兩個 p 都 < 0.05）。

- [ ] **Step 1：查文獻**：用網路搜尋查證 8–15 篇，至少包含 Harris & Gurel (1986)、Shleifer (1986)、Brown & Warner (1985)，以及指數或 ETF 換股前提前交易的近期研究。每篇確認 DOI 或出版頁存在後才寫進 `refs.bib`。
- [ ] **Step 2：寫失敗的測試**（加到 `tests/test_paper.py`；`SET_DECIMALS`、`SET_PERCENTS` 依本篇的固定值設定，例如 0.05、95）：

```python
REQUIRED = {"harris1986", "shleifer1986", "brown1985"}

def test_every_reference_has_url_or_doi(): ...        # 照 3-4
def test_no_result_numbers_typed_by_hand(): ...       # 照 3-4
def test_headline_verdicts_match_results():
    s = _results()["summary"]
    sig = lambda t: t["p"] < 0.05 and t["placebo_p"] < 0.05
    meta = _query("headline")[0]["value"]
    assert meta == {"gap_sig": sig(s["main"]["added"]["gap"]),
                    "after_sig": sig(s["main"]["added"]["after"]),
                    "early_gap_sig": sig(s["early"]["added"]["gap"])}
    assert meta["gap_sig"] is False and meta["early_gap_sig"] is True   # 已上線網站的口徑
```

- [ ] **Step 3：確認失敗**：`uv run pytest tests/test_paper.py -v` → FAIL（沒有 `refs.bib`、沒有 `<headline>`）。
- [ ] **Step 4：寫正文**：照 Global Constraints 的章節和口徑。Method 寫事前設定（兩個 commit hash 和說明）、兩個 p 的規則、安慰劑檢定、MDE（DESIGN.md 已寫 0.85 倍標準差，論文用 JSON 的數字重算時要說明）。Robustness 用 `robust` 的三項。Appendix 是逐次事件表（`events`，主要樣本加對照樣本）。每一句結論旁邊加 `#assert` 守住方向和顯著與否。
- [ ] **Step 5：通過**：`uv run python run.py paper`；`uv run pytest -q` 全過；打開 PDF，確認 5–7 頁（不含附錄），圖、表、文獻都正常。
- [ ] **Step 6：Commit**：`git add -- paper/main.typ paper/refs.bib site/0056-rebalance.pdf tests/test_paper.py`；`git commit -m "論文正文和參考文獻"`。

### Task 4：網站連結、README、完整驗證

**Files：** Modify `site/index.html`、`README.md`、`tests/test_site.py`

- [ ] **Step 1：寫失敗的測試**（`tests/test_site.py`）：

```python
def test_site_links_paper():
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert 'href="0056-rebalance.pdf"' in html
    assert (ROOT / "site" / "0056-rebalance.pdf").stat().st_size > 50_000
```

- [ ] **Step 2：確認失敗**：`uv run pytest tests/test_site.py::test_site_links_paper -v` → FAIL。
- [ ] **Step 3：實作**：`<footer>` 第一行加 `<p><a href="0056-rebalance.pdf">Working paper（英文，PDF）</a>：方法、文獻和完整結果。</p>`。README 加一節「論文」：PDF 位置、`uv run python run.py paper` 重新產生、數字來自 `results/results.json`。
- [ ] **Step 4：完整驗證**：
  - `uv run python run.py` 跑兩次；`git status --short` 除了這個 task 的檔案外沒有變動（PDF、SVG、JSON、data.js 的 bytes 都不變）。
  - `uv run pytest -q` 全過，記下測試數量。
- [ ] **Step 5：Commit**：`git add -- site/index.html README.md tests/test_site.py`；`git commit -m "網站和 README 連到論文"`。

### Task 5：獨立審查和修正

- [ ] **Step 1：派一位審查者（新的 subagent）**，給他 spec、這份計畫和 repo 路徑，要他檢查：每一句結論都有 JSON 支撐、口徑沒有比網站強、事前和事後分清楚、文獻真實存在（抽查 DOI）、程式重跑後 bytes 不變。這是 1-2 第一次被獨立審查，連分析程式一起看。
- [ ] **Step 2：修正**審查者的問題，每個修正都要有測試或 assert 守住；分析程式的錯誤如果會改變網站數字，**停下來問使用者**（這會改變已上線的結論）。
- [ ] **Step 3：Commit**：`git commit -m "依審查修正"`（只加有改的檔案）。

---

## 1-1（`Work/1-1-cbc-rates-financial-stocks`，PDF 名 `cbc-rates-financial-stocks.pdf`）

### Task 6：結果 JSON、檢定力、paper 步驟

和 Task 1 一樣（分支、依賴、`write_json`、config、`run.paper`、`test_results_json_matches_data_js`、`test_paper_compiles`、`test_pdf_is_deterministic`），PDF 名換掉；`main()` 在 `export.write_data_js(...)` 之後寫 JSON。唯一差別：JSON 多一個 `power` 欄位，data.js 不加。所以 `test_results_json_matches_data_js` 改成比較「去掉 `power` 之後」相等。

**Interfaces：**
- Produces：`study/power.py`：`power(sd: float, n: int, effect: float, alpha: float = 0.05) -> float`（單樣本雙尾 t 檢定，非中心 t 分佈 `scipy.stats.nct`）；`mde(sd: float, n: int, alpha: float = 0.05, target: float = 0.8) -> float`（用 `scipy.optimize.brentq` 解 `power(sd, n, x) = target`）。
- `results.json` 的 `power`：`{"cut": {"sd": …, "n": …, "mde": …, "at": {"0.01": …, "0.02": …, "0.03": …}}, "hike": {…}}`，用 `per_event` 裡 `group == "diff"`（壽險型減銀行型）的 `d0_4`，按方向分。若 `per_event` 沒有 `diff` 列，就用每次事件的 `life − bank` 算。

- [ ] **Step 1：寫失敗的測試**（`tests/test_power.py`）：

```python
def test_power_at_zero_effect_is_alpha():
    assert power(0.02, 15, 0.0) == pytest.approx(0.05, abs=1e-9)

def test_power_matches_known_value():
    # d = 1, n = 10, two-sided 5%: G*Power gives 0.8031
    assert power(1.0, 10, 1.0) == pytest.approx(0.8031, abs=0.001)

def test_mde_gives_target_power():
    assert power(0.02, 15, mde(0.02, 15)) == pytest.approx(0.8, abs=1e-6)
```

加上 Task 1 那三個測試。
- [ ] **Step 2：確認失敗**：`uv run pytest tests/test_power.py tests/test_paper.py -v` → FAIL。
- [ ] **Step 3：實作** `study/power.py`、`write_json`、config、`run.paper`，`main()` 算 `power` 放進 JSON 的 payload（`clean()` 之後再加，data.js 那份不加）。
- [ ] **Step 4：通過**：`uv run python run.py`；`git diff --exit-code site/data.js` → 沒有輸出；`uv run pytest -q` 全過。
- [ ] **Step 5：Commit**：`git commit -m "論文骨架：結果 JSON、檢定力、paper 步驟"`（只加有改的檔案）。

### Task 7：論文的圖

同 Task 2。`hashsalt = "cbc-rates-financial-stocks"`。圖：`fig1_paths.svg`（降息和升息各一格，銀行型、壽險型的平均 CAR 路徑，用 `paths` 和 `meta.rel_days`）、`fig2_events.svg`（逐次事件 d0_4 的壽險減銀行，按日期排，降息和升息不同標記，用 `events`）。測試同 Task 2，檔名換掉。Commit：`論文的兩張圖`。

### Task 8：論文正文和參考文獻

同 Task 3。必要文獻：Brown & Warner (1985)、Flannery & James (1984)、Bernanke & Kuttner (2005)，加上利率對壽險公司股價的研究（查證後才放）。`<headline>` metadata：`{"cut_diff_sig": …, "cut_diff_negative": …}`，`sig` 用 `summary.cut.diff.d0_4.p` 和 `summary.cut.diff.placebo_p`；測試斷言 `cut_diff_sig is False and cut_diff_negative is True`。Results 必須寫 `power` 的 MDE 和 1、2、3 個百分點的檢定力，標明事後算的。Limitations 寫 2887 的風險（只用文字）、2008–09 危機（`robust.ex_crisis`）、`meta.price_index_events` 用價格指數的事件。Commit：`論文正文和參考文獻`。

### Task 9：網站連結、README、完整驗證

同 Task 4，PDF 名換掉。Commit：`網站和 README 連到論文`。

### Task 10：獨立審查和修正

同 Task 5，另外要審查者檢查檢定力的算法和說法。

---

## 1-3（`Work/1-3-foreign-futures-positions`，PDF 名 `foreign-futures-positions.pdf`）

### Task 11：結果 JSON、paper 步驟

同 Task 1，PDF 名換掉。1-3 的 `run.py` 有 `--check-only`，保留；`paper` 這個參數另外處理（`sys.argv[1] == "paper"` 時只編 PDF）。`main()` 在 `write_data_js` 後寫 JSON。Commit：`論文骨架：結果 JSON 和 paper 步驟`。

### Task 12：論文的圖

同 Task 2。`hashsalt = "foreign-futures-positions"`。圖：`fig1_series.svg`（外資淨部位 `series.net` 和加權指數 `series.taiex`，上下兩格）、`fig2_tests.svg`（`tests` 裡主要、次要、事後檢查各列的 `b` 和 95% CI，按 `role` 分組並標明）、`fig3_backtest.svg`（`backtest` 三種做法的累積淨值）。Commit：`論文的三張圖`。

### Task 13：論文正文和參考文獻

同 Task 3。必要文獻：Newey & West (1987)，加上 COT 部位資訊含量（例如 Wang 2003）和台灣三大法人期貨部位的研究（查證後才放）。`<headline>` metadata：`{"main_sig": …, "change_sig": …, "within_year_sig": …}`，取 `tests` 裡 `id` 為 `main`、`change`、`within_year` 的 `significant`；測試斷言 `main_sig is False`。年化報酬取 `backtest.<name>.costs["1"].annual_return`（網站標題用的就是這個成本等級；先在 `site/index.html` 確認 `c(…, 1)` 對應的成本，再在論文寫清楚）。`change`（次要、事前）和 `within_year`（事後）放 Results 正文，各有一段；`change_offset_1…4` 結果不穩定也要寫。Commit：`論文正文和參考文獻`。

### Task 14：網站連結、README、完整驗證

同 Task 4，PDF 名換掉。Commit：`網站和 README 連到論文`。

### Task 15：獨立審查和修正

同 Task 5，另外要審查者特別檢查反向線索有沒有被淡化。

---

## 收尾

- [ ] 三個 repo 都在 `paper` 分支、測試全過、審查修完。
- [ ] 給使用者一份交接清單：三句結論、三份 PDF 的路徑、審查改了什麼、還沒決定的事。問使用者要不要合併到 main 並 push（push 後 Pages 會自動部署）。
- [ ] 更新記憶檔 `resume-project-2026.md`。
