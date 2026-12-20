# Circadian: usage

Start with the [saved replay](../README.md). Run commands from the folder containing the Circadian package.

## Commands

| Command | What it does |
|---|---|
| `demo [--open] [--keep new-dir] [-o out.html]` | One-command tour on a synthetic repo with a planted pattern. |
| `report [repo] [--name NAME] [-o out.html] [--since 2020-01-01] [--max-fixes 400] [--settle-days 30] [--as-of YYYY-MM-DD] [--people 5] [--anon] [--no-cache] [--json out.json]` | Analyse a repo and write the HTML report. Saves the profile in `.git/` unless you use `--no-cache`. |
| `check [repo] [--profile saved.json] [--hour H] [--strict] [-v]` | Offer a review prompt for a higher historical link rate. It ignores the contributor-adjusted estimate. The hook calls this. With `--profile`, replay a saved repo report without consulting Git. |
| `replicate A.json B.json -o study.html [--json study.json] [--pilot p.json ...] [--prereg prereg.md] [--title "..."]` | Pool several `report --json` files into one study page. See below. |
| `audit [repo] [--since DATE] [--settle-days 30] [--as-of YYYY-MM-DD] [--name NAME] [-n 50] [--seed 2026] [--max-fixes 400] [-o PATH]` | Write a sheet of random traced pairs for you to check by hand. See below. |
| `audit-score audit.md` | Score the filled sheet: precision with a 95% range. |
| `install-hook [repo] [--strict] [--force]` | Add the optional review prompt. Never overwrites an existing hook unless you pass `--force`. |

## Local hooks

Use this for personal review. The check uses a saved profile and your clock. It never reads staged code. Run `check` with `-v` to see a missing repository or cache. A local check skips these errors and returns success, even in strict mode. An invalid explicit `--profile` returns 2.

The installer embeds absolute paths to Python and Circadian. It refuses hook directories outside Git metadata and symlinks at the hook file, even with `--force`. Keep machine paths out of tracked hooks. For an existing private shell hook, add the printed line once before its final exit. To uninstall, remove just that line. For a generated hook, remove the printed file only if it is unchanged. Keep any other custom logic.

## Re-testing the 2011 claim on many repos

See the [executable example](../study/README.md#recompute-the-pooled-numbers) for pooling saved reports. To pool your own, run `report` once per repo with `--anon` and a different `--json` output path. Give the files to `replicate`.

Two windows are fixed in advance: **primary** = midnight-4 AM (hours 0-3) and **secondary** = 8 AM-noon (hours 8-11). Each repo's window is compared with that same repo's other hours. `--pilot` files are shown in their own table and never pooled. `--prereg` pastes your pre-registration text into the page word for word. `--json` writes every per-repo and pooled number.

What the columns mean:

- **Commits**: settled commits left after filtering in the analysis window. **Window commits**: those written in the window.
- **Window rate** and **Other-hours rate**: the share of counted commits linked to possible later fixes, inside the window and in all other hours.
- **Rate ratio [95% range]**: window rate divided by other-hours rate. 1 means no difference; above 1 means the window is riskier. If a count is 0 or 100%, half a commit is added to each count first and the row says "corrected".
- **Verdict**: *riskier* if the whole range is above 1, *safer* if it is below 1, otherwise *not clearly different*. A repo with fewer than 20 window commits says "too little data": it is shown but left out of the pool.

Repos with no other hours or zero linked commits across both groups are excluded. The pool needs at least 2 eligible repos, else the page says "not enough repos to pool". The headline uses the random-effects result, which lets each repo have its own true ratio. The fixed-effect result is shown beside it. **Q** and **I²** say how much the repos disagree beyond chance (I² of 0% means they agree about as much as chance allows). The forest plot has one row per pooled repo and a diamond for the pooled random-effects result.

## Check the tracer yourself

Save audit sheets **outside the checkout**. They include commit subjects, filenames, source and diffs. Only `audit.md` and `circadian-audit-*.md` are ignored here. Custom names and other repositories may have no protection. The [tracked sheets](../study/AUDIT-LICENSES.md) quote other projects; their notices are in `study/audits/THIRD-PARTY-NOTICES.md`.

Run this in bash or zsh from the README folder after the optional synthetic demo. Use a private directory outside the checkout. The first line creates a temporary directory under the system temporary path. For a lasting copy, use your own private location.

```bash
private_dir="$(mktemp -d)"
python3 -m circadian audit ../circadian-synthetic --as-of 2026-12-10 -n 50 --seed 2026 -o "$private_dir/audit.md"
python3 -m circadian audit-score "$private_dir/audit.md"
```

An untouched sheet has no decided items. Read each pair, tick one box with `[x]` and rerun the last command. The sample takes at most one pair per fix. For repeatable sampling, hold the Git revision, code, tool versions, options and seed fixed. A seed alone cannot fix a changing pool. For both `report` and `audit`, `--as-of` sets the settling clock to 00:00 UTC on that date. It does not limit which fixes Git can see.

Git attributes the excerpt to a candidate origin. The text and line numbers come from the fix's parent and may differ from the origin. Check both revisions. Failed diffs can hide links. New reports show these failures in the terminal and HTML and record the count as `meta.skipped_diffs` in JSON. Deletion-only commits may enter the denominator even though they leave no added lines to trace.

Tick **real bug origin** if the origin plausibly caused the bug. Tick **not a bug origin** for unrelated changes, moves or formatting. Use **can't tell** for uncertainty. The score divides likely origins by decided pairs and includes a 95% Wilson range. Ambiguous, undecided and unticked pairs are excluded.
