# Circadian: usage

The full command reference, moved here from the [README](../README.md) to keep it short. Nothing was cut.

## Commands

| Command | What it does |
|---|---|
| `demo [--open] [--keep new-dir] [-o out.html]` | One-command tour on a synthetic repo with a planted pattern. |
| `report [repo] [--name NAME] [-o out.html] [--since 2020-01-01] [--max-fixes 400] [--settle-days 30] [--people 5] [--anon] [--no-cache] [--json out.json]` | Analyse a repo and write the HTML report. Saves the profile in `.git/` unless you use `--no-cache`. |
| `check [repo] [--profile saved.json] [--hour H] [--strict] [-v]` | Warn if now (or hour H) is a risky hour. The hook calls this. With `--profile`, replay a saved repo report without consulting Git. |
| `replicate A.json B.json -o study.html [--json study.json] [--pilot p.json ...] [--prereg prereg.md] [--title "..."]` | Pool several `report --json` files into one study page. See below. |
| `audit [repo] [--since DATE] [--settle-days 30] [--name NAME] [-n 50] [--seed 2026] [--max-fixes 400] [-o audit.md]` | Write a sheet of random traced pairs for you to check by hand. See below. |
| `audit-score audit.md` | Score the filled sheet: precision with a 95% range. |
| `install-hook [repo] [--strict] [--force]` | Add the pre-commit nudge. Never overwrites an existing hook unless you pass `--force`. |

## Re-testing the 2011 claim on many repos

One repo can't settle a claim. `replicate` pools the saved numbers from many repos:

```bash
python3 -m circadian report /path/to/repo1 --anon --json repo1.json
python3 -m circadian report /path/to/repo2 --anon --json repo2.json
python3 -m circadian replicate repo1.json repo2.json -o study.html --json study.json \
    --title "Midnight-4 AM, many repos"
```

Two windows are fixed in advance: **primary** = midnight-4 AM (hours 0-3) and **secondary** = 8 AM-noon (hours 8-11). Each repo's window is compared with that same repo's other hours. `--pilot` files are shown in their own table and never pooled. `--prereg` pastes your pre-registration text into the page word for word. `--json` writes every per-repo and pooled number.

What the columns mean:

- **Commits**: settled commits left after filtering in the analysis window. **Window commits**: those written in the window.
- **Window rate** and **Other-hours rate**: the share of counted commits linked to possible later fixes, inside the window and in all other hours.
- **Rate ratio [95% range]**: window rate divided by other-hours rate. 1 means no difference; above 1 means the window is riskier. If a count is 0 or 100%, half a commit is added to each count first and the row says "corrected".
- **Verdict**: *riskier* if the whole range is above 1, *safer* if it is below 1, otherwise *not clearly different*. A repo with fewer than 20 window commits says "too little data": it is shown but left out of the pool.

Repos with no other hours or zero linked commits across both groups are excluded. The pool needs at least 2 eligible repos, else the page says "not enough repos to pool". The headline uses the random-effects result, which lets each repo have its own true ratio. The fixed-effect result is shown beside it. **Q** and **I²** say how much the repos disagree beyond chance (I² of 0% means they agree about as much as chance allows). The forest plot has one row per pooled repo and a diamond for the pooled random-effects result.

## Check the tracer yourself

The tracer is a heuristic, so check it on your own repo. `audit` runs the same tracing as `report`, draws random pairs (an origin commit and the fix that changed its lines), and writes a Markdown sheet. At most one pair comes from each fix commit, and the same `--seed` gives the same sample.

```bash
python3 -m circadian audit /path/to/repo -n 50 --seed 2026 -o audit.md
# open audit.md, read each pair, and tick one box per pair with [x]
python3 -m circadian audit-score audit.md
```

Each pair shows the origin and the fix (id, subject, date), the file, the lines as the origin wrote them, and the fix's change around those lines. Tick **real bug origin** if the origin plausibly caused the bug the fix repairs, **not a bug origin** if the fix is not a bug fix or the origin only moved or reformatted the lines, and **can't tell** when you can't judge. `audit-score` prints the counts and the precision (real divided by real plus not) with a 95% Wilson range. "Can't tell" and unticked pairs are listed but left out of the precision.
