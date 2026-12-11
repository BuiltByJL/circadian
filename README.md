# Circadian

**What time of day does your repo write its bugs?**

Circadian reads a git repository's history. It traces every bug fix back to the commit that wrote the broken lines, then asks: were those commits written at a particular hour? It draws a 24-hour clock of the answer. It can also nudge you before you commit at an hour that is clearly riskier *for your repo*.

![Circadian report on the Flask repository](docs/report-flask.png)

*The real report for [pallets/flask](https://github.com/pallets/flask): 3,832 commits and 365 bug fixes traced. More on what it found [below](#what-it-found-on-a-real-repo-flask).*

## Try it in 30 seconds

You need Python 3 (tested on 3.14) and git. Nothing to install, no account, no network, and nothing leaves your machine.

```bash
# in this folder (download it with the green "Code" button, or git clone)
python3 -m circadian demo --open
```

This builds a small **synthetic** repo in a temp folder. Its history is invented, with a planted late-night bug pattern. Circadian then finds the pattern, opens the report, and shows the nudge firing at 2 AM. It takes about 5 seconds.

Then point it at any real repo with its full history:

```bash
python3 -m circadian report /path/to/your/repo --anon     # writes circadian-<repo>.html
python3 -m circadian install-hook /path/to/your/repo      # optional: warn-only pre-commit nudge
```

## Why

In 2011, Eyolfson, Tan and Lam studied the Linux kernel and PostgreSQL. They found that commits made between midnight and 4 AM were buggier than commits made at other times ("Do Time of Day and Developer Experience Affect Commit Bugginess?", MSR 2011). They suggested a tool that warns developers at risky times. Fifteen years later, you still can't easily ask that question of *your own* repo. Circadian is that tool. It answers honestly: when your history shows no risky hour, it says so. We also used it to re-test the 2011 claim on 9 popular repos, with the rules written down first. The midnight effect [did not hold up](#did-the-2011-midnight-effect-hold-up-a-pre-registered-re-test-on-9-repos).

## What it found on a real repo (Flask)

Run on Dec 9, 2026, on Flask at commit `49943b5a`, with `--max-fixes 100000 --anon` so every fix commit is traced (Circadian commit `fb3b902`). Of 3,832 commits, 1,515 touched only docs, lock or data files, 150 came from bots and 10 were bulk reformats. Those can never be traced as needing a fix, so they are left out. That leaves 2,157 commits, and 365 fix commits were traced.

| Time of day | Commits | Later needed a fix | 95% range | Size alone predicts | Who alone predicts | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Midnight-4 AM | 171 | 15% | 10%-21% | 13% | 16% | not clearly different |
| 4-8 AM | 120 | 6.7% | 3.4%-13% | 14% | 10% | **safer than usual** |
| 8 AM-noon | 466 | 12% | 9.0%-15% | 14% | 12% | not clearly different |
| Noon-4 PM | 632 | 14% | 11%-17% | 13% | 13% | not clearly different |
| 4-8 PM | 447 | 14% | 11%-18% | 13% | 14% | not clearly different |
| 8 PM-midnight | 321 | 15% | 12%-20% | 13% | 13% | not clearly different |
| **All** | **2,157** | **13%** | | | | |

- **The 2011 midnight effect did not show up in Flask.** Circadian says that plainly instead of drawing a scary chart.
- 4-8 AM comes out safer. Commit size doesn't explain it: size alone predicts 14%. *Who* commits then explains part of it: those authors' own averages in the other hours predict 10%.
- One single hour, **5-6 PM**, stands out: 27 of 116 commits (23%) later needed a fix. It still clears the average after allowing for 24 hours compared at once. Its 4-hour block doesn't, so this is a lead to check, not a law.
- Six blocks are tested at once, so one can be flagged by chance about 1 time in 4. Treat the 4-8 AM result as a lead, not a finding.
- These results held across three versions of the tracer (below): no riskier block, 4-8 AM safer, 5-6 PM a lead.

The report shown above came from `--anon`, so it shows no names. Tracing all of it took about 17 seconds on a Mac.

## How accurate is the tracer?

Every number above rests on the tracer's guess that "this fix repaired lines that commit wrote". So we checked that guess by hand. `circadian audit` picks random traced pairs (one per fix, fixed seed), and a reader opens each pair and marks it: real bug origin, not one, or can't tell.

| Tracer version | Pairs checked | Real bug origin | 95% range |
|---|---:|---:|---:|
| v1 (first build) | 46 | 24% | 14%-38% |
| v2 (skip changelogs, ignore whitespace and bulk reformats) | 48 | 42% | 29%-56% |
| **v3 (final: also follow code moved between files)** | **48** | **35%** | **23%-50%** |

**About 1 in 3 traced links is a real bug origin.** The v3 number is the one we report. We decided before running it that v3 was the last tracer change and its check would be reported whatever it said. The v2 and v3 ranges overlap, so the drop from 42% to 35% may be chance. The rest are mostly "fixes" that weren't really bugs, or code that broke later for other reasons.

Honest limits of this check: the pairs were read by Claude, an AI reader, not a human, and only one reader. Close calls could move the v3 number between about 31% and 42%. Plain SZZ tracers are known to be noisy, so treat every rate in this README as a rough signal. You can run the same check on your own repo: `python3 -m circadian audit /path/to/repo`, then `audit-score`.

## Did the 2011 midnight effect hold up? A pre-registered re-test on 9 repos

Flask is one repo. So we wrote the rules down first (Dec 9, about 11:20 PM, in our own notes; there is no outside timestamp), before cloning anything: PostgreSQL (one of the two 2011 projects) plus the 8 most-starred Python repos that are 5+ years old, are mostly `.py` files, and aren't lists, tutorials or forks. Same settings for every repo (`report --max-fixes 400 --anon --json`), no per-repo tuning, and no repo dropped after its result. Five picks failed the "mostly `.py`" rule after cloning (sherlock, fastapi, pytorch, PaddleOCR, django) and were replaced by the next ones down the list. Each skip was logged before any report ran.

**What changed after the rules were first written (all before any result):**
- The "5+ years old" and "no forks" parts were an amendment. We added them after reading the GitHub star list (names, stars, dates only), because the plain list was mostly new AI-agent projects with short histories.
- The tracer changed twice after the rules (v2 and v3, see the accuracy section above). Both changes were made on Flask, before any re-test repo ran, and applied to every repo the same way.
- The "at least 20 midnight commits to be pooled" cutoff was not in the written rules. We set it when pooling.

![Forest plot of the 9-repo re-test](docs/replication-forest.png)

**Result: no.** Across the 7 repos with enough data, midnight-4 AM commits later needed a fix about as often as commits at other hours:

| Pool | Rate ratio | 95% range | Verdict |
|---|---:|---:|---|
| Pre-registered (inverse-variance, fixed effect) | 1.06 | 0.92-1.22 | not clearly different |
| Random effects (lets each repo differ) | 0.99 | 0.77-1.26 | not clearly different |
| Secondary: 8 AM-noon vs other hours (9 repos) | 0.95 | 0.85-1.06 | not clearly different |

A rate ratio of 1 means "no difference". The fixed-effect pool is the one we wrote down first, so it is the main number here. The forest plot and the `replicate` page lead with random effects (0.99) because the repos disagree more than chance (I² = 53%); both say the same thing. Flask, the pilot, kept out of the pool, gives 1.11 (0.76-1.62).

- **One repo goes the other way:** tensorflow/models, 1.63 (1.14-2.33). With 9 repos tested, one can come out "riskier" by chance. Its tracer accuracy was also the lowest we measured (below).
- **PostgreSQL, the 2011 repo, had too little data.** The fixed `--max-fixes 400` covers only its newest ~1,255 commits, and just 19 of those were made midnight-4 AM. The same cap means three repos cover only recent months: PostgreSQL since Aug 2026, transformers since Sep 2026, home-assistant since Oct 2026. Those commits have had little time to be fixed. A full-history PostgreSQL run would be a new, not pre-registered test, so we didn't swap it in.
- The repos disagree more than chance alone would explain (I² = 53%). The full page, with every per-repo number and the pre-registration word for word, is made by `replicate` from the per-repo JSON files (not in this repo yet).

**Tracer accuracy on these repos** (extra check, added after the results; 20 random pairs each, seed 2029, read by Claude, an AI reader):

| Repo | Real bug origin | 95% range |
|---|---:|---:|
| tensorflow/models | 25% (5/20) | 11%-47% |
| postgres/postgres | 30% (6/20) | 15%-52% |
| huggingface/transformers | 40% (8/20) | 22%-61% |
| Flask (48 pairs, above) | 35% | 23%-50% |

So the tracer is right about 1 time in 3 on other repos too. A noisy tracer blurs real differences toward "no difference", so this re-test can't rule out a small midnight effect. What it shows is that a large, easy-to-see one isn't there.

## How it works

1. **Find the bug fixes.** These are commits whose message looks like a fix ("fix", "bug", "crash", "regression"...). Bot commits and typo, docs and formatting fixes are skipped.
2. **Trace each fix back** (the SZZ method: Śliwerski, Zimmermann and Zeller, 2005). The lines a fix changed existed in the commit just before it. `git blame` on that earlier version shows which commit wrote each of those lines. Those commits *later needed a fix*.
3. **Group by the author's local hour,** taken from the timestamp on the author's own clock, not UTC.
4. **Check whether it's really the hour.** Each 4-hour block gets three checks:
   - **Chance:** a 95% Wilson confidence interval. A block is called *riskier* or *safer* only when the whole interval sits above or below the repo average. Hours with fewer than 20 commits are hatched as "too little data". The tallest single hour is checked against the fact that 24 hours are being compared at once.
   - **Commit size:** big commits touch more lines, so fixes land on them more often. "Size alone predicts" is the share you'd expect from commit size alone.
   - **Who:** some people simply commit at night. "Who alone predicts" is the share you'd expect from each author's own average, if the hour didn't matter.

   When either prediction matches the real share, the headline says so.
5. **Leave out the last 30 days.** Their bugs may not have been found yet.

The **receipts** section lists real commit pairs: a commit, and the fix that later changed its lines. Anyone can check them with `git show`.

**The nudge:** `circadian check` reads the saved profile in `.git/circadian.json`. It warns only when the current hour falls in a block that is clearly riskier for you (or for the repo, if you have too few commits). It suggests re-reading the diff, running the tests, or waiting until morning. It never blocks a commit unless you install the hook with `--strict`, and a broken profile never blocks one either.

## Commands

| Command | What it does |
|---|---|
| `demo [--open] [-o out.html]` | One-command tour on a synthetic repo with a planted pattern. |
| `report [repo] [-o out.html] [--since 2020-01-01] [--max-fixes 400] [--settle-days 30] [--people 5] [--anon] [--json out.json]` | Analyse a repo and write the HTML report. Also saves the profile in `.git/`. |
| `check [repo] [--hour H] [--strict] [-v]` | Warn if now (or hour H) is a risky hour. The hook calls this. |
| `replicate A.json B.json -o study.html [--json study.json] [--pilot p.json ...] [--prereg prereg.md] [--title "..."]` | Pool several `report --json` files into one study page. See below. |
| `audit [repo] [-n 50] [--seed 2026] [--max-fixes 400] [-o audit.md]` | Write a sheet of random traced pairs for you to check by hand. See below. |
| `audit-score audit.md` | Score the filled sheet: precision with a 95% range. |
| `install-hook [repo] [--strict] [--force]` | Add the pre-commit nudge. Never overwrites an existing hook unless you pass `--force`. |

## Re-testing the 2011 claim on many repos

One repo can't settle a claim. `replicate` pools the saved numbers from many repos:

```bash
python3 -m circadian report /path/to/repo1 --anon --json repo1.json
python3 -m circadian report /path/to/repo2 --anon --json repo2.json
python3 -m circadian replicate repo1.json repo2.json -o study.html --json study.json \
    --prereg prereg.md --title "Midnight-4 AM, many repos" --pilot pilot.json
```

Two windows are fixed in advance: **primary** = midnight-4 AM (hours 0-3) and **secondary** = 8 AM-noon (hours 8-11). Each repo's window is compared with that same repo's other hours. `--pilot` files are shown in their own table and never pooled. `--prereg` pastes your pre-registration text into the page word for word. `--json` writes every per-repo and pooled number.

What the columns mean:

- **Commits**: all settled commits in the repo. **Window commits**: those written in the window.
- **Window rate** and **Other-hours rate**: the share of commits that later needed a fix, inside the window and in all other hours.
- **Rate ratio [95% range]**: window rate divided by other-hours rate. 1 means no difference; above 1 means the window is riskier. If a count is 0 or 100%, half a commit is added to each count first and the row says "corrected".
- **Verdict**: *riskier* if the whole range is above 1, *safer* if it is below 1, otherwise *not clearly different*. A repo with fewer than 20 window commits says "too little data": it is shown but left out of the pool.

The pool needs at least 2 eligible repos, else the page says "not enough repos to pool". The headline uses the random-effects result, which lets each repo have its own true ratio. The fixed-effect result is shown beside it. **Q** and **I²** say how much the repos disagree beyond chance (I² of 0% means they agree about as much as chance allows). The forest plot has one row per pooled repo and a diamond for the pooled random-effects result.

## Check the tracer yourself

The tracer is a heuristic, so check it on your own repo. `audit` runs the same tracing as `report`, draws random pairs (an origin commit and the fix that changed its lines), and writes a Markdown sheet. At most one pair comes from each fix commit, and the same `--seed` gives the same sample.

```bash
python3 -m circadian audit /path/to/repo -n 50 --seed 2026 -o audit.md
# open audit.md, read each pair, and tick one box per pair with [x]
python3 -m circadian audit-score audit.md
```

Each pair shows the origin and the fix (id, subject, date), the file, the lines as the origin wrote them, and the fix's change around those lines. Tick **real bug origin** if the origin plausibly caused the bug the fix repairs, **not a bug origin** if the fix is not a bug fix or the origin only moved or reformatted the lines, and **can't tell** when you can't judge. `audit-score` prints the counts and the precision (real divided by real plus not) with a 95% Wilson range. "Can't tell" and unticked pairs are listed but left out of the precision.

## Limits (read these)

- **A pattern, not a cause.** Late-night commits can differ in other ways too, such as deadline rushes. The size and "who" checks cover two of those, not all of them.
- **SZZ is a heuristic.** Some "fix" commits aren't bug fixes. Some bugs are never fixed, or never called a fix. Blame can point at a commit that only moved a line. `-w` ignores whitespace-only changes. Fixes that only rename or delete a file don't blame anything.
- **Time zones are only as good as the author's clock.** A commit made on a server set to UTC records UTC.
- **Rebases and squashes rewrite times.** Repos that squash every pull request show merge times, not writing times. In the re-test, 402 transformers commits and 214 home-assistant commits carry GitHub's own clock (+0000), so their hour may not be the author's.
- **Speed:** by default only the newest 400 fix commits are traced. When some are left out, the stats cover only commits since the oldest traced fix, so old and new commits get a fair chance. Use `--max-fixes 100000` to trace everything.
- Files git can't blame are counted and shown in the report, never silently dropped. Shallow and partial clones can't be traced fully.
- **People:** use `--anon` before you share a report. A per-person bug rate is easy to misread as a judgement of that person.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

The tests build small throwaway git repos with exact commit times. For example, they check that a bug written at 2 AM and fixed at noon is blamed on the 2 AM commit. They check that filenames with spaces, quotes and accents are traced, that a broken profile never blocks a commit, and that a fake night effect caused by commit size, or by one careless night owl, is caught. There are 101 tests in all, covering the report, the nudge, `--anon`, `replicate`, `audit` and the tracer's skip rules.

## Credits and AI use

- Method: Śliwerski, Zimmermann & Zeller, "When Do Changes Induce Fixes?" (MSR 2005). Question: Eyolfson, Tan & Lam (MSR 2011). All code here is original. No code was copied from other SZZ projects.
- Built by Jayden Ling for GenHacks Open 2026. The first commit is from Dec 9, 2026. AI coding assistants (Anthropic's Claude) helped write the code, tests and docs.

MIT License.
