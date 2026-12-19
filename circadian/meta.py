"""Pool several repos' hour-of-day numbers into one answer. Pure functions: no files, no network.

For each repo and each pre-registered window of hours, compare "commits written in the window that later needed
a fix" with "commits written in all other hours" as a rate ratio, then combine the repos' log rate ratios with
inverse-variance weights (fixed effect) and the DerSimonian-Laird random-effects model.
"""

from __future__ import annotations

import math
from statistics import NormalDist

Z = NormalDist().inv_cdf(0.975)  # 1.95996..., for a 95% range
MIN_WINDOW_COMMITS = 20

# Study windows use recorded author hours, 0-23.
WINDOWS = {
    "primary": {"name": "midnight-4 AM", "hours": (0, 1, 2, 3)},
    "secondary": {"name": "8 AM-noon", "hours": (8, 9, 10, 11)},
}


def rate_ratio(k_w: float, n_w: float, k_r: float, n_r: float) -> dict | None:
    """Rate ratio of the window (k_w of n_w commits needed a fix) against the rest (k_r of n_r).

    The 95% range comes from log RR with SE = sqrt(1/kW - 1/nW + 1/kR - 1/nR).
    If kW or kR is 0 or equals its n, add 0.5 to each k and 1 to each n first, and flag `corrected`.
    Returns None when either side is empty or neither side has events.
    """
    if n_w <= 0 or n_r <= 0 or k_w == k_r == 0:
        return None
    corrected = k_w in (0, n_w) or k_r in (0, n_r)
    if corrected:
        k_w, k_r, n_w, n_r = k_w + 0.5, k_r + 0.5, n_w + 1, n_r + 1
    log_rr = math.log((k_w / n_w) / (k_r / n_r))
    se = math.sqrt(1 / k_w - 1 / n_w + 1 / k_r - 1 / n_r)
    return {"rr": math.exp(log_rr), "low": math.exp(log_rr - Z * se), "high": math.exp(log_rr + Z * se),
            "log_rr": log_rr, "se": se, "corrected": corrected}


def verdict(low: float, high: float) -> str:
    if low > 1:
        return "riskier"
    if high < 1:
        return "safer"
    return "not clearly different"


def validate_hours(hours: list[dict], total: int) -> None:
    labels = {f"{hour:02d}:00" for hour in range(24)}
    if len(hours) != 24 or {h["label"] for h in hours} != labels:
        raise ValueError("expected 24 hourly entries labelled 00:00 to 23:00")
    for h in hours:
        n, k = h["commits"], h["needed_fix"]
        if type(n) is not int or type(k) is not int or not 0 <= k <= n:
            raise ValueError("invalid hourly counts")
    if type(total) is not int or total != sum(h["commits"] for h in hours):
        raise ValueError("inconsistent commit total")


def window_counts(hours: list[dict], window_hours) -> tuple[int, int, int, int]:
    """(kW, nW, kR, nR) from a report's 24 per-hour buckets."""
    by_hour = {int(h["label"][:2]): h for h in hours}
    if len(hours) != 24 or sorted(by_hour) != list(range(24)):
        raise ValueError("expected 24 hourly entries labelled 00:00 to 23:00")
    k_w = sum(by_hour[h]["needed_fix"] for h in window_hours)
    n_w = sum(by_hour[h]["commits"] for h in window_hours)
    k_all = sum(h["needed_fix"] for h in hours)
    n_all = sum(h["commits"] for h in hours)
    return k_w, n_w, k_all - k_w, n_all - n_w


def repo_window(hours: list[dict], window_hours) -> dict:
    """One repo, one window: counts, rates, rate ratio, range, verdict, and whether it may be pooled."""
    k_w, n_w, k_r, n_r = window_counts(hours, window_hours)
    row = {"window_needed_fix": k_w, "window_commits": n_w, "other_needed_fix": k_r, "other_commits": n_r,
           "window_rate": k_w / n_w if n_w else None, "other_rate": k_r / n_r if n_r else None,
           "rr": None, "low": None, "high": None, "log_rr": None, "se": None, "corrected": False}
    est = rate_ratio(k_w, n_w, k_r, n_r)
    if est:
        row.update(est)
    if n_w < MIN_WINDOW_COMMITS:
        row.update(eligible=False, verdict="too little data")
    elif n_r and k_w == k_r == 0:
        row.update(eligible=False, verdict="no traced fixes to compare")
    elif est is None:
        row.update(eligible=False, verdict="no other hours to compare")
    else:
        row.update(eligible=True, verdict=verdict(est["low"], est["high"]))
    return row


def pool(rows: list[dict]) -> dict:
    """Fixed-effect and DerSimonian-Laird random-effects pooling of the eligible rows' log rate ratios."""
    use = [r for r in rows if r["eligible"]]
    if len(use) < 2:
        return {"pooled": False, "n_repos": len(use), "note": "not enough repos to pool"}
    y = [r["log_rr"] for r in use]
    w = [1 / r["se"] ** 2 for r in use]
    sw = math.fsum(w)
    fe = math.fsum(wi * yi for wi, yi in zip(w, y)) / sw
    fe_se = 1 / math.sqrt(sw)
    q = math.fsum(wi * (yi - fe) ** 2 for wi, yi in zip(w, y))
    df = len(use) - 1
    i2 = max(0.0, (q - df) / q) * 100 if q > 0 else 0.0
    c = sw - math.fsum(wi * wi for wi in w) / sw
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    w_re = [1 / (1 / wi + tau2) for wi in w]
    sw_re = math.fsum(w_re)
    re = math.fsum(wi * yi for wi, yi in zip(w_re, y)) / sw_re
    re_se = 1 / math.sqrt(sw_re)

    def pack(mu: float, se: float) -> dict:
        return {"rr": math.exp(mu), "low": math.exp(mu - Z * se), "high": math.exp(mu + Z * se),
                "log_rr": mu, "se": se}

    return {"pooled": True, "n_repos": len(use), "fixed": pack(fe, fe_se), "random": {**pack(re, re_se), "tau2": tau2},
            "q": q, "df": df, "i2": i2}


def analyse_repo(data: dict, name: str | None = None) -> dict:
    """Read one `report --json` dict. Raises ValueError (with a plain message) if it is not one."""
    try:
        everyone = data["everyone"]
        hours = everyone["hours"]
        # Full reports have both totals. For partial hourly series, derive
        # the denominator from the same observations as the window rates.
        total = everyone["total"]
        if "needed_fix" not in everyone:
            total = sum(h["commits"] for h in hours)
        validate_hours(hours, total)
        if "needed_fix" in everyone and everyone["needed_fix"] != sum(h["needed_fix"] for h in hours):
            raise ValueError("inconsistent linked total")
        out = {"repo": str(name or data.get("repo") or "repo"), "commits": total, "windows": {}}
        for key, win in WINDOWS.items():
            out["windows"][key] = repo_window(hours, win["hours"])
    except (KeyError, TypeError, IndexError) as e:
        raise ValueError(f"not a circadian report JSON (missing {e})") from e
    return out


def study(repos: list[dict], pilots: list[dict] | None = None) -> dict:
    """`repos` and `pilots` are analyse_repo() results. Pilots are shown but never pooled."""
    out = {"min_window_commits": MIN_WINDOW_COMMITS, "windows": {}}
    for key, win in WINDOWS.items():
        rows = [{"repo": r["repo"], "commits": r["commits"], **r["windows"][key]} for r in repos]
        pil = [{"repo": r["repo"], "commits": r["commits"], **r["windows"][key]} for r in pilots or []]
        out["windows"][key] = {"name": win["name"], "hours": list(win["hours"]), "repos": rows, "pilot": pil,
                               "pooled": pool(rows)}
    return out
