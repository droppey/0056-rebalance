// Every result below is read from results.json; prose that depends on a result is guarded by an assert.
#let r = json("/results/results.json")
#let S = r.summary
#let M = S.main.added
#let E = S.early.added
#let MR = S.main.removed
#let ER = S.early.removed
#let R = r.robust
#let PR = r.pressure

// ---------- formatting ----------
#let fmt(x, d: 2) = {
  if x == none { return "—" }
  let y = calc.round(calc.abs(x), digits: d)
  let parts = str(y).split(".")
  let frac = if parts.len() > 1 { parts.at(1) } else { "" }
  while frac.len() < d { frac += "0" }
  let body = if d > 0 { parts.at(0) + "." + frac } else { parts.at(0) }
  if x < 0 and y > 0 { "−" + body } else { body }
}
#let pc(x, d: 1) = if x == none { "—" } else { fmt(100 * x, d: d) + "%" }
#let spc(x, d: 1) = if x > 0 { "+" + pc(x, d: d) } else { pc(x, d: d) }
#let pv(p) = if p < 0.001 { "< 0.001" } else { fmt(p, d: 3) }
#let pe(p) = if p < 0.001 { "< 0.001" } else { "= " + fmt(p, d: 3) }
#let ci(t) = [[#pc(t.ci_low), #pc(t.ci_high)]]
#let words = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
#let nw(n) = if n < words.len() { words.at(n) } else { str(n) }
#let citet(key) = cite(key, form: "prose")

// ---------- derived values ----------
#let sig(t) = t.p < 0.05 and t.placebo_p < 0.05
#let pp(t) = [_t_-test _p_ #pe(t.p), placebo _p_ #pe(t.placebo_p)]
#let split(t) = (t.p < 0.05) != (t.placebo_p < 0.05)
#let windows = ("pre", "a0", "gap", "transition", "after")
#let wname = (pre: "Before (A−5 to A−1)", a0: "Day A", gap: "Gap (A+1 to C−1)",
  transition: "Buying (C to C+4)", after: "After (C+5 to C+24)")
#let sd(t) = calc.abs(t.mean / t.t) * calc.sqrt(t.n)
#let mde = 0.85 * sd(M.gap)
#let added-ev = r.events.filter(e => e.added_stocks.len() > 0)
#let main-ev = added-ev.filter(e => e.main)
#let early-ev = added-ev.filter(e => not e.main)
#let gaps = main-ev.map(e => e.gap_days)
#let n-early-stocks = early-ev.map(e => e.added_stocks.len()).sum()
#let n-pr-2212 = PR.points.filter(p => p.date == "2022-12").len()
#let year(d) = d.slice(0, 4)

// the prose below says these things; stop the build if the results ever disagree
#assert(M.gap.n == r.meta.n_main and E.gap.n == r.meta.n_early)
#assert(M.gap.n == 13)  // the prose spells it out as "thirteen"
#assert(year(r.events.filter(e => not e.main).first().c) == "2008" and year(r.events.filter(e => not e.main).last().c) == "2019")
#assert(M.gap.mean > 0 and not sig(M.gap) and M.gap.p > 0.05 and M.gap.placebo_p < 0.05)
#assert(M.after.mean < 0 and not sig(M.after) and M.after.p > 0.05 and M.after.placebo_p < 0.05)
#assert(("pre", "a0", "transition").all(w => not sig(M.at(w)) and M.at(w).p > 0.05 and M.at(w).placebo_p > 0.05))
#assert(sig(E.gap) and E.gap.mean > 0 and sig(E.after) and E.after.mean < 0)
#assert(E.gap.mean < M.gap.mean and E.after.mean > M.after.mean)
#assert(split(E.pre) and split(E.transition) and not sig(E.a0))
#assert(windows.all(w => not sig(MR.at(w))))
#assert(sig(ER.gap) and ER.gap.mean < 0 and windows.filter(w => sig(ER.at(w))) == ("gap",))
#assert(PR.p > 0.05 and PR.b < 0)
#assert(R.gap.ex_method_change.mean > 0 and R.gap.ex_method_change.p > 0.05)
#assert(R.gap.ex_other_etf.mean > 0 and R.gap.ex_other_etf.mean < M.gap.mean and R.gap.ex_other_etf.p > 0.05)
#assert(R.after.ex_other_etf.mean < 0 and R.after.ex_other_etf.p > 0.05)
#assert(R.gap.stock_level.median > 0 and R.after.stock_level.median < 0)
#assert(R.gap.stock_level.share_positive > 0.5 and R.after.stock_level.share_positive < 0.5)
#assert(mde > M.gap.mean)
#assert(M.pre.mean > 0 and calc.abs(M.a0.mean) < 0.005 and PR.dropped == 1)
#assert(sd(E.gap) < sd(M.gap) and sd(E.after) < sd(M.after))
#assert(M.gap.ci_low < 0 and M.gap.ci_high > E.gap.mean and M.after.ci_high > 0 and M.after.ci_low < E.after.mean)
#assert(calc.abs(MR.gap.mean) < calc.abs(M.gap.mean))

#metadata((gap_sig: sig(M.gap), after_sig: sig(M.after), early_gap_sig: sig(E.gap))) <headline>

// ---------- layout ----------
#set document(title: "Trading Ahead of a Dividend ETF: Index Changes of Taiwan's 0056", author: "Droppey")
#set page(paper: "a4", margin: (x: 2.6cm, y: 2.7cm), numbering: "1")
#set text(font: "New Computer Modern", size: 11pt, lang: "en")
#set par(justify: true, first-line-indent: 1.4em, leading: 0.62em, spacing: 0.62em)
#set heading(numbering: (..nums) => nums.pos().map(str).join("."))
#show heading.where(level: 1): it => block(above: 1.5em, below: 0.8em, text(size: 11.5pt, it))
#show heading.where(level: 2): it => block(above: 1.2em, below: 0.7em, text(size: 11pt, style: "italic", weight: "regular", it))
#set footnote.entry(separator: line(length: 4cm, stroke: 0.5pt))
#show figure.caption: set text(size: 9.5pt)
#show figure.caption: set align(left)
#show figure.where(kind: table): set figure.caption(position: top)
#set figure(placement: auto, gap: 0.9em)
#set table(stroke: none, inset: (x: 5pt, y: 3.5pt))
#show table: set text(size: 9.5pt)
#let rule(w) = table.hline(stroke: w)
#let note(body) = block(width: 100%, above: 0.7em, {
  set align(left)
  set par(justify: true, first-line-indent: 0em)
  text(size: 8.5pt, body)
})

#align(center)[
  #text(size: 15pt, weight: "bold")[Trading Ahead of a Dividend ETF: \ Index Changes of Taiwan's 0056]
  #v(0.9em)
  Droppey#footnote[The accompanying code downloads the raw data, rebuilds every number, table and figure in this paper, and compiles it with one command. Data run to #r.data_through. A companion website in Chinese shows the same results.]
  #v(0.3em)
  #text(size: 10pt)[December 2026]
]
#v(0.8em)
#pad(x: 2.2em)[
  #set text(size: 9.8pt)
  #set par(first-line-indent: 0em)
  *Abstract.* Taiwan's oldest high-dividend ETF, Yuanta's 0056, publishes the stocks it will add several trading days before it starts to buy them. I ask whether added stocks beat the market in that gap. In the #M.gap.n rebalances from #year(r.meta.first_main) to #year(r.meta.last_main), added stocks outperformed the market by #pc(M.gap.mean) on average between the announcement and the index change, and then fell #pc(calc.abs(M.after.mean)) behind it over the following twenty trading days. Neither move meets the rule fixed before any return was computed, under which a result counts only if a _t_-test and a placebo test both reject at 5 percent: the placebo tests reject and the _t_-tests do not (_p_ #pe(M.gap.p) and _p_ #pe(M.after.p)). In the #E.gap.n earlier rebalances, 2008–2019, the same rise and reversal are smaller and pass both tests. Across stocks, the size of the ETF's purchase does not predict the rise.
  #v(0.4em)
  *JEL:* G12, G14, G23. #h(1em) *Keywords:* index effect, exchange-traded funds, price pressure, event study, Taiwan.
]

= Introduction

When a stock enters an index that funds track, those funds must buy it. If the demand curve for a stock slopes down, a known purchase should move the price, and if the change is announced before the funds trade, other traders can buy first and sell to the funds. The evidence from the S&P 500 is the classic case. #citet(<harris1986>) find that prices of added stocks rise on the announcement and largely reverse within weeks, consistent with temporary price pressure, while #citet(<shleifer1986>) finds a rise that does not reverse. After Standard & Poor's began to announce changes several days ahead of their effective date, #citet(<lynch1997>) found that added stocks rose between the announcement and the effective date and fell back part of the way afterwards.

Taiwan's high-dividend ETFs are a new setting for the same question. They have grown quickly since 2020, and each rebalance moves a large block of shares into stocks that are often small relative to the fund. This paper studies the oldest of them, Yuanta's 0056. Its index changes are announced after the close on day A, and the index switches to the new list at the close of day C, a week or two later. Holdings that Yuanta publishes each day show that, from June 2022 on, the fund starts buying at C's close. The question is whether added stocks beat the market between A and C, before the fund buys.

The tests were written down before any return was computed. The main test is the mean cumulative abnormal return (CAR) of added stocks in the gap, A+1 to C−1, over the #M.gap.n rebalances since 2020. A result counts as significant only if two tests, a _t_-test across rebalances and a placebo test, both give _p_ below 0.05.

The gap return is #pc(M.gap.mean) (95 percent interval #ci(M.gap)), and in the twenty trading days after the fund's buying it gives back #pc(calc.abs(M.after.mean)). The placebo tests reject in both windows and the _t_-tests do not, so under the rule set in advance neither is significant. The earlier sample, #E.gap.n rebalances from 2008 to 2019, shows a smaller rise (#pc(E.gap.mean)) and reversal (#pc(E.after.mean)) that pass both tests. The pattern of a rise before the fund buys and a reversal after matches what #citet(<lynch1997>) and #citet(<madhavan2003>) report for the S&P 500 and the Russell indices, but with thirteen events the recent sample cannot establish it alone.

= Data

*Rebalances.* Every index change from January 2008 to June 2026 comes from the technical notices of Taiwan Index Plus Corporation, the Taiwan Stock Exchange subsidiary that runs the exchange's index business; the index itself is compiled by the exchange with FTSE Russell. For each change I record day A, the announcement date, and day C, the last trading day on the old list. Each list was checked against Yuanta's published holdings where those are available. There are #added-ev.len() rebalances that add at least one stock: #M.gap.n from #r.meta.first_main to #r.meta.last_main (the main sample, #r.meta.n_main_added stock-events) and #E.gap.n from 2008 to 2019 (the comparison sample, #n-early-stocks stock-events). The main sample starts in 2020 because from then on every change used a five-day transition and the fund was large. In the main sample, A and C are #calc.min(..gaps) to #calc.max(..gaps) trading days apart. Since 2017, semi-annual reviews in June and December add and remove stocks while quarterly reviews in March and September only remove stocks (whereas in 2011–2016 semi-annual reviews occurred in March and September and added stocks, with removal-only reviews in off quarters), so more rebalances remove stocks than add them.

*Returns.* Daily closing prices, turnover and ex-dividend prices come from FinMind. Returns include dividends: on an ex-date the return is measured from the ex-dividend reference price, not the previous close. High-dividend stocks often go ex-dividend in June and July, close to the rebalances, so this matters. The market return is the TAIEX total-return index.

*Holdings.* Yuanta's daily creation-and-redemption files give the fund's holdings in shares. The number of shares bought in a rebalance is the holding at C+7 minus the holding at C−1; since December 2024 the buying has run past C+5. That difference also contains whatever the fund bought or sold for creations and redemptions over those eight days.

= Method

The abnormal return of a stock is its return minus the market return. Its CAR over a window is the sum of the daily abnormal returns. For each rebalance I average the CARs of the stocks it adds, with equal weights, and drop a stock that lacks any day of the window. Each rebalance is then one observation. Stocks added on the same day move together, and testing them as independent observations would overstate significance @kolari2010; working with rebalance means avoids that, at the cost of few observations. Abnormal returns are not adjusted by a market model. Added stocks have often risen just before they are chosen, which would distort an estimated intercept (alpha) and beta, and with daily data and short windows the simple market adjustment gives similar answers @brown1985.

The five windows, in trading days, are: before (A−5 to A−1), day A, the gap (A+1 to C−1), buying (C to C+4) and after (C+5 to C+24). The announcement comes after the close, so day A should show no reaction. The gap is the main window; the others are secondary.

Each window gets two tests. The _t_-test asks whether the mean CAR across rebalances is zero. The placebo test keeps the same stocks and window length but moves each rebalance's window to a random date more than thirty trading days from every index change. The random windows come from the same years as the sample's own rebalances, and only from windows in which every one of the rebalance's stocks traded. The test draws one such window per rebalance, averages them, and repeats this 1,000 times; the two-sided _p_-value is the share of draws at least as far from the average of all draws as the actual mean, counting the actual mean as one more draw. Centring on the draws, not on zero, answers a different worry: that high-dividend stocks chosen by this index tend to beat the market at any time. A result counts as significant only if both _p_-values are below 0.05. The two tests can disagree in either direction. The _t_-test uses the dispersion across the actual rebalances and the placebo test the dispersion of random windows of the same stocks; when the rebalances differ more from one another than random windows do, the placebo test rejects where the _t_-test does not, and when they differ less the reverse happens.

To ask whether larger purchases move prices more, I define each added stock's buying pressure as the shares the fund bought times the closing price on day C, divided by the stock's average daily turnover in the twenty trading days before A. I regress the stock's CAR from A+1 to C+4 on its buying pressure, with standard errors clustered by rebalance.

These choices were fixed in a design document committed before any return was computed (commit 56e8433 in the project's version history). Two changes followed. The holdings data showed that, from June 2022 on, the fund already holds about a fifth of the new stocks at C's close, so C is the first day of buying, not the last day of the gap, and every window was moved one trading day earlier. The same data showed that since December 2024 the buying runs past C+5, so the purchase is measured with holdings at C+7 instead of C+5. Both changes are in commit 21c1f82, which also added the analysis code, so the version history cannot show that they were made before any return was seen. I state that they were. After publication, an audit led to three corrections to the placebo test, made with the results known: random windows now come from the sample's own years rather than from 2007–2026, a window counts only if all of the rebalance's stocks traded, and the _p_-value is centred on the draws. Each test also now has its own random draws. No verdict changed.

The design document also noted what the main test can detect. With thirteen rebalances, a mean CAR has an 80 percent chance of detection only if it is about 0.85 standard deviations of the rebalance CARs. At the observed dispersion that is #pc(mde), larger than the gap return actually found.

= Results

== Added stocks

@fig-path shows the mean CAR of added stocks in the main sample. It drifts up before the announcement, stays flat on day A, and rises through the gap. After the fund starts buying, the gain fades and the stocks fall behind the market. @tab-main gives every window for both samples.

#figure(
  image("fig1_path.svg", width: 100%),
  caption: [Mean cumulative abnormal return of added and removed stocks, #year(r.meta.first_main)–#year(r.meta.last_main), counted from A−5. Left: aligned on the announcement A, up to C−1 of the shortest gap. Right: aligned on the index change C, from C−1; the fund starts buying at C's close and the shaded days are its buying window. A stock is included only if it has every day from A−5 to C+24, so a stock halted during that span drops out and the path can differ slightly from @tab-main.],
) <fig-path>

#figure(
  block(width: 100%)[#table(
    columns: (auto, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr),
    align: (left, right, right, right, right, right, right),
    rule(0.8pt),
    table.header([], table.cell(colspan: 3, align: center)[#year(r.meta.first_main)–#year(r.meta.last_main) (_n_ = #M.gap.n)],
      table.cell(colspan: 3, align: center)[2008–2019 (_n_ = #E.gap.n)],
      [Window], [Mean], [_t_ _p_], [Placebo _p_], [Mean], [_t_ _p_], [Placebo _p_]),
    rule(0.5pt),
    ..windows.map(w => (wname.at(w), spc(M.at(w).mean), pv(M.at(w).p), pv(M.at(w).placebo_p),
      spc(E.at(w).mean), pv(E.at(w).p), pv(E.at(w).placebo_p))).flatten(),
    rule(0.8pt),
  )
  #note[Each observation is one rebalance: the equal-weighted mean CAR of the stocks it added. The _t_-test is two-sided; the placebo _p_-value is from 1,000 draws of random windows away from index changes, in the same years, centred on the draws. A window counts as significant only if both _p_-values are below 0.05.]],
  caption: [Mean event CAR of added stocks by window.],
) <tab-main>

In the gap, the main sample's mean is #pc(M.gap.mean) (#pp(M.gap)). The placebo test rejects: random windows of the same stocks almost never average this much. The _t_-test does not, because the thirteen rebalances differ widely, from #pc(calc.min(..main-ev.map(e => e.added.gap))) to #pc(calc.max(..main-ev.map(e => e.added.gap))). The after window is a mirror image: #pc(M.after.mean) (#pp(M.after)). By the rule set in advance, neither is significant. No other window comes close in the main sample.

The comparison sample shows smaller and more uniform moves. Added stocks gained #pc(E.gap.mean) in the gap (#pp(E.gap)) and lost #pc(calc.abs(E.after.mean)) afterwards (#pp(E.after)); both pass. Before the announcement and during the buying window one test rejects and the other does not, so neither counts. @fig-windows compares the two samples window by window. The recent rise and reversal are larger, but their intervals are wide enough to include the earlier values and zero.

#figure(
  image("fig2_windows.svg", width: 100%),
  caption: [Mean event CAR of added stocks in each window, with 95 percent _t_ intervals, for the main sample (2020–2026) and the comparison sample (2008–2019).],
) <fig-windows>

== Removed stocks and buying pressure

Removed stocks show nothing in the main sample: no window is significant, and the gap mean is #pc(MR.gap.mean) over #MR.gap.n rebalances. In the comparison sample removed stocks fell #pc(calc.abs(ER.gap.mean)) in the gap (#pp(ER.gap)), the only significant window on that side. #citet(<chen2004>) find for the S&P 500 that additions gain permanently while deletions do not lose permanently; with windows of at most a month, this paper cannot speak to permanence.

Buying pressure does not explain which stocks rose (@fig-pressure). The slope is #fmt(100 * PR.b, d: 2) percentage points of CAR per day of turnover bought (clustered _p_ #pe(PR.p), #PR.n stocks in #PR.clusters rebalances; #nw(PR.dropped) stock has no prices during a trading halt in the window). Stocks the fund bought in large amounts relative to their turnover did not rise more than stocks it barely moved. With #PR.clusters clusters the test has little power, but it gives no support to the simplest price-pressure story. The regression is also fragile in structure: cluster sizes are heavily unbalanced (December 2022 alone supplies #n-pr-2212 of #PR.n observations), the specification omits rebalance fixed effects, and a few heavily traded stocks with large returns (such as in June 2021 and June 2026) sit at the low-pressure end of the distribution.

#figure(
  image("fig3_pressure.svg", width: 100%),
  caption: [Buying pressure and the CAR from A+1 to C+4 for each stock added in the main sample, with the least-squares line.],
) <fig-pressure>

= Robustness

Three checks were fixed in advance. Dropping the December 2022 rebalance, when a new selection method added many stocks at once, leaves the gap at #pc(R.gap.ex_method_change.mean) (_p_ #pe(R.gap.ex_method_change.p), #R.gap.ex_method_change.n rebalances). Dropping the #R.ex_other_etf_dropped stock-events in which another ETF added the same stock within ten trading days of C lowers the gap to #pc(R.gap.ex_other_etf.mean) (_p_ #pe(R.gap.ex_other_etf.p)) and the after window to #pc(R.after.ex_other_etf.mean) (_p_ #pe(R.after.ex_other_etf.p)), so part of the main result may come from other funds' purchases. At the stock level, the median gap CAR is #pc(R.gap.stock_level.median) and #pc(R.gap.stock_level.share_positive, d: 0) of #R.gap.stock_level.n added stocks beat the market in the gap; in the after window the median is #pc(R.after.stock_level.median) and only #pc(R.after.stock_level.share_positive, d: 0) of #R.after.stock_level.n beat it. The rise and reversal are therefore not the work of a few stocks, though stock-level counts treat correlated stocks as independent and are only descriptive.

= Limitations

Thirteen rebalances can detect only large effects; the main test had an 80 percent chance only for a gap return near #pc(mde). Because the placebo test excludes thirty trading days on either side of every index change (including quarterly removal-only reviews), allowed random windows in the main sample fall into a handful of non-June/July and non-December/January strips rather than the same calendar months as the semi-annual additions. A rise between A and C need not be caused by 0056: other high-dividend ETFs may buy the same stocks, and traders may guess the list before it is published, which the drift before A suggests. The multi-ETF overlap check removes only same-direction additions by other high-dividend ETFs within ten trading days of C; it does not adjust for opposite-direction deletions by other funds, and four 00713 and 00878 rebalances during 2020–2026 whose notices lack recorded effective dates are skipped by the filter. The large gain of June 2026 came during a broad rally in memory-chip stocks. The announcement time "after the close" follows the index provider's practice and news timestamps; I did not find the original time for every notice. Buying pressure counts only 0056’s own purchases, and the stock-level regression has unbalanced clusters, no rebalance fixed effects, and a few heavily traded outliers. The comparison between the two samples is descriptive; no test of the difference was set in advance.

= Conclusion

Stocks added to 0056 since 2020 beat the market by #pc(M.gap.mean) between the announcement and the fund's buying, and fell #pc(calc.abs(M.after.mean)) behind it in the month after. The pattern looks like the anticipation and reversal found for large index changes abroad @lynch1997 @madhavan2003 @greenwood2005, and it is significant in the longer 2008–2019 sample. In the recent sample it does not pass the pre-specified rule. The rise also shrinks when stocks that other ETFs bought at the same time are dropped. A trader should not read this as a reliable gain; more rebalances, and the purchases of all high-dividend ETFs together, would be needed to tell how much of the move is 0056’s own. Why index demand moves prices at all, through scarce substitutes @wurgler2002 or limited arbitrage, and what this costs the fund's holders @petajisto2011, is beyond this paper.

// hayagriva prints "Inclusions?." in this style; drop the stray period
#show bibliography: it => { show "?.": "?"; it }
#bibliography("refs.bib", title: "References", style: "chicago-author-date")

#pagebreak()
#set heading(numbering: none)
= Appendix: every rebalance with added stocks

#{
  set text(size: 8.5pt)
  table(
    columns: (auto, auto, auto, auto, 1fr, 1fr, auto),
    align: (left, left, right, right, right, right, left),
    inset: (x: 5pt, y: 2.2pt),
    rule(0.8pt),
    table.header([Announced (A)], [Index change (C)], [Days A→C], [Added], [Gap CAR], [After CAR], [Sample]),
    rule(0.5pt),
    ..added-ev.map(e => (e.a, e.c, str(e.gap_days), str(e.added_stocks.len()), spc(e.added.gap), spc(e.added.after),
      if e.main { "main" } else { "comparison" })).flatten(),
    rule(0.8pt),
  )
}
#note[CARs are equal-weighted means over the added stocks with data for the whole window. Removed stocks and stock-level results are on the companion website and in `results/results.json`.]
