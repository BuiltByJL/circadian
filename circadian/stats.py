"""Turn traced commits into hour-of-day risk numbers with honest uncertainty."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

from .gitdata import Commit
from .szz import BOT

BLOCKS = [(0, 4), (4, 8), (8, 12), (12, 16), (16, 20), (20, 24)]
BLOCK_NAMES = {
    (0, 4): "Midnight-4 AM",
    (4, 8): "4-8 AM",
    (8, 12): "8 AM-noon",
    (12, 16): "Noon-4 PM",
    (16, 20): "4-8 PM",
    (20, 24): "8 PM-midnight",
}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for k successes out of n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    # Avoid rounding a zero lower bound slightly above a zero baseline.
    return (0.0 if k == 0 else max(0.0, centre - half), 1.0 if k == n else min(1.0, centre + half))


@dataclass
class Bucket:
    label: str
    commits: int
    needed_fix: int
    expected: float = 0.0  # fixes we'd expect from commit size alone (0 = not computed)
    expected_who: float = 0.0  # fixes we'd expect from who made the commits (each author's own rate)

    @property
    def rate(self) -> float:
        return self.needed_fix / self.commits if self.commits else 0.0

    def interval(self) -> tuple[float, float]:
        return wilson(self.needed_fix, self.commits)

    def verdict(self, baseline: float, min_commits: int = 20) -> str:
        if self.commits < min_commits:
            return "too little data"
        lo, hi = self.interval()
        if lo > baseline:
            return "riskier than usual"
        if hi < baseline:
            return "safer than usual"
        return "not clearly different"

    def to_dict(self, baseline: float) -> dict:
        lo, hi = self.interval()
        return {**asdict(self), "rate": self.rate, "low": lo, "high": hi, "verdict": self.verdict(baseline),
                "size_ratio": self.size_ratio}

    @property
    def size_ratio(self) -> float | None:
        """Observed fixes / fixes expected from commit size alone. >1 = worse than its commit sizes explain."""
        return self.needed_fix / self.expected if self.expected > 0 else None


@dataclass
class Profile:
    who: str  # "everyone" or an email
    total: int
    needed_fix: int
    hours: list[Bucket]
    blocks: list[Bucket]
    excluded_recent: int
    excluded_bot: int = 0  # bot-authored commits, left out: the tracer never counts bot fixes either
    excluded_format: int = 0  # bulk reformat commits (black, isort...): blame looks through them, so they never get blamed
    excluded_untraceable: int = 0  # commits whose files are all skipped by the tracer (docs, lock, data): never blamable
    kept_shas: frozenset = frozenset()  # the commits these numbers are made of

    @property
    def baseline(self) -> float:
        return self.needed_fix / self.total if self.total else 0.0

    def block_for_hour(self, hour: int) -> Bucket:
        for (a, b), bucket in zip(BLOCKS, self.blocks):
            if a <= hour < b:
                return bucket
        raise ValueError(hour)

    def to_dict(self) -> dict:
        return {
            "who": self.who,
            "total": self.total,
            "needed_fix": self.needed_fix,
            "baseline": self.baseline,
            "excluded_recent": self.excluded_recent,
            "excluded_bot": self.excluded_bot,
            "excluded_untraceable": self.excluded_untraceable,
            "excluded_format": self.excluded_format,
            "hours": [b.to_dict(self.baseline) for b in self.hours],
            "blocks": [b.to_dict(self.baseline) for b in self.blocks],
        }


def size_band_rates(commits: list[Commit], induced: dict[str, list[str]], sizes: dict[str, int]):
    """Split commits into 3 equal-count size bands; return (band edges, fix rate per band)."""
    vals = sorted(sizes.get(c.sha, 0) for c in commits)
    if len(vals) < 30:
        return None
    edges = (vals[len(vals) // 3], vals[2 * len(vals) // 3])
    counts, bad = [0, 0, 0], [0, 0, 0]
    for c in commits:
        b = band(sizes.get(c.sha, 0), edges)
        counts[b] += 1
        bad[b] += c.sha in induced
    overall = sum(bad) / len(commits)
    return edges, [bad[i] / counts[i] if counts[i] else overall for i in range(3)]


def author_rates(commits: list[Commit], induced: dict[str, list[str]], min_commits: int = 20):
    """Each author's own share of commits that later needed a fix. Authors with few commits share one pooled rate.

    Used to ask "is it the hour, or who commits at that hour?": if a block's share matches what its authors'
    own averages predict, the people explain the difference, not the clock.
    """
    if len(commits) < 30:
        return None
    n: dict[str, int] = {}
    bad: dict[str, int] = {}
    for c in commits:
        n[c.email] = n.get(c.email, 0) + 1
        bad[c.email] = bad.get(c.email, 0) + (c.sha in induced)
    small = [e for e in n if n[e] < min_commits]
    pooled_n = sum(n[e] for e in small)
    pooled = sum(bad[e] for e in small) / pooled_n if pooled_n else 0.0
    rates = {e: bad[e] / n[e] for e in n if n[e] >= min_commits}
    return lambda email: rates.get(email, pooled)


def adjusted_interval(k: int, n: int, tests: int) -> tuple[float, float]:
    """Wilson interval widened for `tests` comparisons at once (Bonferroni, 95% overall)."""
    from statistics import NormalDist

    return wilson(k, n, z=NormalDist().inv_cdf(1 - 0.025 / tests))


def band(size: int, edges: tuple[int, int]) -> int:
    return 0 if size <= edges[0] else (1 if size <= edges[1] else 2)


def build_profile(commits: list[Commit], induced: dict[str, list[str]], who: str = "everyone",
                  email: str | None = None, settle_days: int = 30, now: datetime | None = None,
                  sizes: dict[str, int] | None = None, untraceable: set[str] | None = None,
                  format_commits: set[str] | None = None) -> Profile:
    """Count commits and fix-inducing commits per hour.

    Left out of every number: commits newer than `settle_days` (nobody has had time to find their bugs yet),
    commits by bots, bulk-format commits (`format_commits`), and commits in `untraceable` (all their files are ones the tracer skips, so they could never
    be marked as needing a fix and would only make their hour look safer).

    "Size alone" and "who alone" expectations for a 4-hour block are computed with that block left out,
    so a real hour effect cannot leak into the rates that are meant to explain it away.
    """
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=settle_days)
    untraceable = untraceable or set()
    format_commits = format_commits or set()
    hours = [Bucket(f"{h:02d}:00", 0, 0) for h in range(24)]
    excluded = bots = skipped = formatted = 0
    kept = []
    for c in commits:
        if email and c.email != email:
            continue
        if c.when > cutoff:
            excluded += 1
        elif BOT.search(c.author) or BOT.search(c.email):
            bots += 1
        elif c.sha in format_commits:
            formatted += 1
        elif c.sha in untraceable:
            skipped += 1
        else:
            kept.append(c)
    bands, who_rate = {}, {}
    for bi, (lo, hi) in enumerate(BLOCKS):
        rest = [c for c in kept if not lo <= c.hour < hi]
        bands[bi] = size_band_rates(rest, induced, sizes) if sizes else None
        who_rate[bi] = author_rates(rest, induced) if not email else None
    for c in kept:
        b = hours[c.hour]
        bi = c.hour // 4
        b.commits += 1
        if c.sha in induced:
            b.needed_fix += 1
        if bands[bi]:
            b.expected += bands[bi][1][band(sizes.get(c.sha, 0), bands[bi][0])]
        if who_rate[bi]:
            b.expected_who += who_rate[bi](c.email)
    blocks = []
    for a, z in BLOCKS:
        blocks.append(Bucket(BLOCK_NAMES[(a, z)], sum(h.commits for h in hours[a:z]),
                             sum(h.needed_fix for h in hours[a:z]), sum(h.expected for h in hours[a:z]),
                             sum(h.expected_who for h in hours[a:z])))
    total = sum(h.commits for h in hours)
    bad = sum(h.needed_fix for h in hours)
    return Profile(who=who, total=total, needed_fix=bad, hours=hours, blocks=blocks, excluded_recent=excluded,
                   excluded_bot=bots, excluded_untraceable=skipped, excluded_format=formatted, kept_shas=frozenset(c.sha for c in kept))
