"""Windows, event-level CARs, t-tests and the placebo test."""
import numpy as np
import pandas as pd
from scipy import stats

from study.config import EXCLUDE_AROUND, N_PLACEBO, POST_HI, POST_LO, PRE, SEED, TRANSITION

# window name -> (start, end) positions from an event row; both ends included
WINDOWS = {
    "pre": lambda e: (e.ia - PRE, e.ia - 1),
    "a0": lambda e: (e.ia, e.ia),
    "gap": lambda e: (e.ia + 1, e.ic - 1),
    "transition": lambda e: (e.ic, e.ic + TRANSITION - 1),
    "after": lambda e: (e.ic + POST_LO, e.ic + POST_HI),
}


def abnormal_returns(stock_ret: pd.DataFrame, mkt_ret: pd.Series) -> pd.DataFrame:
    return stock_ret.sub(mkt_ret, axis=0)


def stock_cars(ar: pd.DataFrame, i0: int, i1: int, stocks: list[str]) -> pd.Series:
    """Each stock's CAR over positions i0..i1; a stock missing any day of the window is left out."""
    if i0 < 0 or i1 >= len(ar):
        raise ValueError(f"window {i0}..{i1} runs past the data")
    w = ar.iloc[i0:i1 + 1][[s for s in stocks if s in ar.columns]]
    return w.sum(skipna=False).dropna()


def event_car(ar: pd.DataFrame, i0: int, i1: int, stocks: list[str]) -> float:
    c = stock_cars(ar, i0, i1, stocks)
    return float(c.mean()) if len(c) else float("nan")


def ttest(values) -> dict:
    x = pd.Series(values, dtype=float).dropna()
    if len(x) < 2:
        return {"mean": float(x.mean()) if len(x) else float("nan"), "t": np.nan, "p": np.nan, "n": len(x),
                "ci_low": np.nan, "ci_high": np.nan}
    t, p = stats.ttest_1samp(x, 0.0)
    half = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return {"mean": float(x.mean()), "t": float(t), "p": float(p), "n": len(x),
            "ci_low": float(x.mean() - half), "ci_high": float(x.mean() + half)}


def allowed_days(n_days: int, change_positions) -> np.ndarray:
    """True where a day is more than EXCLUDE_AROUND trading days from every change day C."""
    k = np.arange(n_days)
    ok = np.ones(n_days, bool)
    for c in change_positions:
        ok &= np.abs(k - c) > EXCLUDE_AROUND
    return ok


def placebo_pool(ar: pd.DataFrame, stocks: list[str], length: int, ok: np.ndarray) -> np.ndarray:
    """The group's mean CAR for every window of `length` days that lies entirely on allowed days.

    Only windows in which every stock of the group traded count, so a newly listed stock never leaves a partial basket.
    """
    x = ar[[s for s in stocks if s in ar.columns]]
    sums = x.rolling(length).sum()  # a NaN anywhere in the window makes that stock's sum NaN
    means = sums.mean(axis=1, skipna=False).to_numpy()
    win_ok = pd.Series(ok).rolling(length).min().fillna(0).astype(bool).to_numpy()
    vals = means[win_ok]
    return vals[~np.isnan(vals)]


def placebo_p(real_values, pools: list[np.ndarray], n_iter: int = N_PLACEBO, seed: int = SEED) -> float:
    """Two-sided: how often one random window per event gives a mean at least as far from the placebo mean as the real one.

    Centred on the placebo mean, so stocks that drift up at any time do not count as an event effect.
    Events with a missing real CAR or an empty pool (no complete window of their stocks) are left out of both sides.
    """
    real_arr = np.asarray(real_values, float)
    keep = [k for k, p in enumerate(pools) if len(p) and not np.isnan(real_arr[k])]
    if not keep:
        return float("nan")
    real = float(real_arr[keep].mean())
    pools = [pools[k] for k in keep]
    rng = np.random.default_rng(seed)
    sims = np.array([np.mean([p[rng.integers(len(p))] for p in pools]) for _ in range(n_iter)])
    centre = sims.mean()
    return (1 + int((np.abs(sims - centre) >= abs(real - centre)).sum())) / (1 + n_iter)


def cluster_ols(y, x, groups) -> dict:
    """y = a + b x, with standard errors clustered by `groups` (t with G-1 degrees of freedom)."""
    y, x, g = np.asarray(y, float), np.asarray(x, float), np.asarray(groups)
    X = np.column_stack([np.ones_like(x), x])
    bread = np.linalg.inv(X.T @ X)
    beta = bread @ X.T @ y
    u = y - X @ beta
    labels = np.unique(g)
    meat = sum(np.outer(X[g == k].T @ u[g == k], X[g == k].T @ u[g == k]) for k in labels)
    n, G = len(y), len(labels)
    V = G / (G - 1) * (n - 1) / (n - 2) * bread @ meat @ bread
    se = float(np.sqrt(V[1, 1]))
    t = float(beta[1] / se)
    return {"a": float(beta[0]), "b": float(beta[1]), "se": se, "t": t,
            "p": float(2 * stats.t.sf(abs(t), G - 1)), "n": n, "clusters": G}
