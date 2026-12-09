"""Build a SYNTHETIC repo with a planted late-night bug pattern.

For testing the chart and as a labelled fallback in the demo only.
Its numbers are invented by this script and must never be presented as real findings.

Usage: python3 demo/make_synthetic_repo.py /path/to/new/repo [--commits 600] [--seed 7]
"""

from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.helpers import commit, init  # noqa: E402

# Planted truth: chance a commit gets "fixed" later, by hour block.
PLANTED = {0: 0.30, 4: 0.12, 8: 0.08, 12: 0.10, 16: 0.10, 20: 0.16}
HOUR_WEIGHTS = [3, 2, 1, 1, 1, 1, 1, 2, 4, 6, 8, 8, 6, 7, 8, 8, 7, 6, 5, 5, 6, 6, 5, 4]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--commits", type=int, default=600)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    repo = Path(a.path)
    if repo.exists():
        sys.exit(f"{repo} already exists; pick a new path")
    init(repo)
    files = [f"src/mod{i}.py" for i in range(40)]
    contents = {f: [f"value_{j} = {j}" for j in range(30)] for f in files}
    day = datetime(2023, 1, 2)
    pending = []  # (file, line) written by a commit that is destined to need a fix
    for n in range(a.commits):
        day += timedelta(hours=rng.uniform(6, 30))
        hour = rng.choices(range(24), weights=HOUR_WEIGHTS)[0]
        when = day.replace(hour=hour, minute=rng.randrange(60))
        f = rng.choice(files)
        line = rng.randrange(30)
        # Sometimes fix an earlier bad line first (a daytime-ish fix commit).
        if pending and rng.random() < 0.5:
            bf, bl = pending.pop(rng.randrange(len(pending)))
            contents[bf][bl] = f"value_{bl} = {bl}  # corrected {n}"
            commit(repo, {bf: "\n".join(contents[bf]) + "\n"}, f"Fix wrong value in {bf}",
                   (when - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S-05:00"))
        contents[f][line] = f"value_{line} = {n}"
        commit(repo, {f: "\n".join(contents[f]) + "\n"}, f"Update {f}", when.strftime("%Y-%m-%dT%H:%M:%S-05:00"))
        block = max(b for b in PLANTED if b <= hour)
        if rng.random() < PLANTED[block]:
            pending.append((f, line))
    print(f"SYNTHETIC repo written to {repo}")


if __name__ == "__main__":
    main()
