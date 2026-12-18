"""The paper's three figures, as SVG files whose bytes do not change between runs."""
import io
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

MAIN = "#257de0"   # categorical slot 1
EARLY = "#f47230"  # categorical slot 2 (below 3:1 on white, so it is always named by the legend)
INK, INK2 = "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
DASH = (0, (6, 4))
STYLE = {
    "svg.hashsalt": "0056-rebalance", "svg.fonttype": "path",
    "font.family": "DejaVu Sans", "font.size": 8.5, "text.color": INK,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.linewidth": 0.8,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
    "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
    "legend.frameon": False, "legend.fontsize": 8,
}
WINDOWS = [("pre", "Before\nA−5…A−1"), ("a0", "Day A"), ("gap", "Gap\nA+1…C−1"),
           ("transition", "Buying\nC…C+4"), ("after", "After\nC+5…C+24")]


def _save(fig, out: Path) -> None:
    buf = io.BytesIO()
    fig.savefig(buf, format="svg", metadata={"Date": None}, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_bytes(buf.getvalue().replace(b"\r\n", b"\n"))


def path(res: dict, out: Path) -> None:
    """Figure 1: mean CAR of added and removed stocks, main sample, from A−5; left panel by day A, right by day C."""
    with plt.rc_context(STYLE):
        fig, (left, right) = plt.subplots(1, 2, figsize=(6.5, 2.9), sharey=True,
                                          gridspec_kw={"width_ratios": [3, 5], "wspace": 0.08})
        for side, style, label in (("added", {"color": MAIN, "linewidth": 2}, "Added stocks"),
                                   ("removed", {"color": INK2, "linewidth": 1.5, "linestyle": DASH},
                                    "Removed stocks")):
            p = res["paths"][side]
            left.plot(p["a_offsets"], 100 * np.array(p["a"]), **style)
            right.plot(p["c_offsets"], 100 * np.array(p["c"]), label=label, **style)
        for ax, day in ((left, "A"), (right, "C")):
            ax.axhline(0, color=AXIS, linewidth=0.8)
            ax.axvline(0, color=INK2, linewidth=1, linestyle=DASH)
            ax.set_xlabel(f"Trading days from day {day}")
        left.set_title("Around the announcement (A)", loc="left", fontsize=8.5)
        right.set_title("From the index change (C); buying starts at C's close", loc="left", fontsize=8.5)
        right.axvspan(-0.5, 4.5, color="#efefef", linewidth=0, zorder=0)
        left.set_ylabel("Cumulative abnormal return (%)")
        right.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="none", framealpha=0.92)
        _save(fig, out)


def windows(res: dict, out: Path) -> None:
    """Figure 2: mean event CAR with 95% interval in each window, 2020–2026 and 2008–2019 added stocks."""
    x = np.arange(len(WINDOWS))
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(6.5, 2.9))
        ax.axhline(0, color=AXIS, linewidth=0.8)
        for k, (sample, color, marker, label) in enumerate((("main", MAIN, "o", "2020–2026"),
                                                             ("early", EARLY, "s", "2008–2019"))):
            s = res["summary"][sample]["added"]
            m = np.array([s[w]["mean"] for w, _ in WINDOWS]) * 100
            lo = np.array([s[w]["ci_low"] for w, _ in WINDOWS]) * 100
            hi = np.array([s[w]["ci_high"] for w, _ in WINDOWS]) * 100
            xs = x + (k - 0.5) * 0.24
            ax.errorbar(xs, m, yerr=[m - lo, hi - m], fmt=marker, color=color, ecolor=color, elinewidth=1.4,
                        markersize=5, capsize=0, label=f"{label} (n = {s['gap']['n']})")
        ax.set_xticks(x, [label for _, label in WINDOWS])
        ax.set_ylabel("Mean event CAR (%), 95% interval")
        ax.legend(loc="lower left")
        _save(fig, out)


def pressure(res: dict, out: Path) -> None:
    """Figure 3: each added stock's buying pressure against its CAR from A+1 to C+4, with the fitted line."""
    p = res["pressure"]
    xs = np.array([q["pressure"] for q in p["points"]])
    ys = np.array([q["car"] for q in p["points"]]) * 100
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(6.5, 2.9))
        ax.axhline(0, color=AXIS, linewidth=0.8)
        ax.scatter(xs, ys, s=14, color=MAIN, alpha=0.7, linewidths=0)
        grid = np.linspace(0, xs.max(), 50)
        ax.plot(grid, 100 * (p["a"] + p["b"] * grid), color=INK, linewidth=1.5, linestyle=DASH,
                label="Least-squares line")
        ax.set_xlabel("Buying pressure: shares bought × price ÷ 20-day mean turnover (days of turnover)")
        ax.set_ylabel("CAR, A+1 to C+4 (%)")
        ax.legend(loc="upper right")
        _save(fig, out)


def draw_all(res: dict, out_dir: Path) -> list[Path]:
    files = [Path(out_dir) / n for n in ("fig1_path.svg", "fig2_windows.svg", "fig3_pressure.svg")]
    for draw, f in zip((path, windows, pressure), files):
        draw(res, f)
    return files
