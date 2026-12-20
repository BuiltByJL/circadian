# Circadian

**Would you review a 2 AM commit twice?** Circadian looks for hours when a Git repo's commits were more often linked to later fixes. It draws a 24-hour clock and can remind you to check the diff before you commit.

Across seven eligible projects, **we found no clear midnight increase**. Individual histories can look different. Use this for your own review. Do not rank contributors or judge people by their hours. Whether a prompt prevents bugs is UNVERIFIED.

## First demo, replay a saved report

From the folder containing this README, use Python 3.9+ and Git. No install or account is required.

```bash
python3 -m circadian check --profile study/repos/tensorflow__models.json --hour 2 -v
python3 -m circadian check --profile study/repos/tensorflow__models.json --hour 10 -v
```

These simulate two hours using the same [saved TensorFlow Models report](study/repos/tensorflow__models.json). Expect an optional review prompt at 2 AM and none at 10 AM. Each check took **under a second** on the author's Mac.

Why prompt at 2 AM? From midnight to 4 AM, 30 of 311 commits linked to later fixes. That's **9.6%** against **6.1%** overall. The same mix of contributors at other hours predicts **9.3%**, close to what we saw. The prompt uses the raw comparison. It ignores the contributor-adjusted estimate and does not inspect staged code.

## Optional synthetic demo

The demo took between about 7 and 66 seconds on the author's Mac, depending on what else was running. Use a new folder next to this checkout. The generated Git history has a planted late-night pattern.

```bash
python3 -m circadian demo --keep ../circadian-synthetic
git -C ../circadian-synthetic --no-pager log -1 -p --grep='^Fix wrong value'
```

Open `circadian-demo-SYNTHETIC.html`. The second command shows an invented correction. To inspect the specific fix in the first example, use the Git command printed in the HTML. The report includes the demo path. Check it before sharing.

## Try the hook

Continue with the synthetic repo above. To analyze your own project instead, substitute its full clone path throughout. The final command installs an optional local pre-commit hook.

```bash
python3 -m circadian report ../circadian-synthetic --anon --people 0
python3 -m circadian check ../circadian-synthetic --hour 2 -v
python3 -m circadian install-hook ../circadian-synthetic
```

The report is `circadian-circadian-synthetic.html` for this example. The hook uses a snapshot. Rerun `report` to refresh it. By default it only suggests a review. Keep this installation in place. To uninstall, remove the unchanged hook at the printed path. [Existing hooks and custom paths](docs/USAGE.md#local-hooks) need special care.

**Privacy.** Analysis runs locally. Git settings and browser behavior are outside the tool's control. `--anon` hides commit subjects and the default people table. Repo names and commit IDs remain visible. The private cache in `.git/circadian.json` can contain emails. Use `--no-cache` to skip it when you only want a report. Save [audit sheets](docs/USAGE.md#check-the-tracer-yourself) outside the checkout. They include subjects, filenames, source and diffs. The three tracked sheets quote other open-source projects; keep [their notices](study/audits/THIRD-PARTY-NOTICES.md) with them.

## Why

[Eyolfson, Tan and Lam (2011)](https://patricklam.ca/papers/11.msr.time-of-day.pdf) reported more bug-linked commits between midnight and 4 AM in a study of Linux and PostgreSQL. They suggested warning developers. Circadian asks how that pattern looks in other histories using a different tracer.

**No clear pooled difference.** Seven of nine projects had enough midnight commits. Their fixed-effect rate ratio was **1.06** (95% interval **0.92 to 1.22**). A ratio of 1 means equal rates. The diamond below shows a second estimate that allows effects to vary by repo. Both intervals include 1.

<img src="docs/replication-forest.png" alt="Nine project results and seven pooled rows. Random-effects ratio 0.99, interval 0.77 to 1.26." width="640">

[Recompute both estimates](study/) from the saved data. These are associations with possible fixes. The tracer can miss bugs and flag innocent changes.

## What it found on a real repo (Flask)

<img src="docs/flask-clock.svg" alt="Flask clock with a lower observed rate from 4 to 8 AM and a 13% average" width="400">

Longer wedges show higher link rates. Faint wedges have fewer commits. The green arc marks the four-hour block with a lower rate. “Safer” and “riskier” only refer to traced link rates.

At [pallets/flask](https://github.com/pallets/flask/commit/49943b5a9441) commit `49943b5a`, the Dec 19 rerun with `--max-fixes 100000 --anon --no-cache` matched the [saved pilot](study/pilot/flask.json) on every rate and count they share. The [rerun's own numbers](study/pilot/flask-2026-12-19.json) are saved too, including the two counts the older file lacks. It took about 20 to 35 seconds on one Mac.

Of 3,832 non-merge commits, the tool excluded 1,515 with no counted lines, 150 bot matches and 10 formatting matches. It examined **365 possible fixes**. Of those, **216** linked to at least one counted commit. One file hit the 60-line limit. In total **287 of 2,157** counted commits linked to later fixes.

| Time of day | Commits | Linked to later fix | 95% range | Size alone predicts | Who alone predicts | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Midnight-4 AM | 171 | 15% | 10%-21% | 13% | 16% | not clearly different |
| 4-8 AM | 120 | 6.7% | 3.4%-13% | 14% | 10% | **safer than usual** |
| 8 AM-noon | 466 | 12% | 9.0%-15% | 14% | 12% | not clearly different |
| Noon-4 PM | 632 | 14% | 11%-17% | 13% | 13% | not clearly different |
| 4-8 PM | 447 | 14% | 11%-18% | 13% | 14% | not clearly different |
| 8 PM-midnight | 321 | 15% | 12%-20% | 13% | 13% | not clearly different |
| **All** | **2,157** | **13%** | | | | |

No four-hour block had a clearly higher rate. The lower 4 to 8 AM rate is exploratory because the six block comparisons are unadjusted. One hour, 5 to 6 PM, exceeded the overall rate even after adjusting for 24 comparisons (27 of 116, 23%). Its four-hour block did not.

For an example, compare [`71e10be2`](https://github.com/pallets/flask/commit/71e10be28665eee6a919045f9e5d8773508dc756) and [`92ce20ee`](https://github.com/pallets/flask/commit/92ce20eeacf5de24803abaf70a3658806fa4d74f) in Flask. The first was timestamped 3:08 AM local time. The second touched its lines nine full days later.

## How accurate is the tracer?

Claude, a single AI reader per sample, classified pairs sampled with at most one origin per fix. The denominator includes only decided pairs. In v3, **17 of 48** were labelled likely bug origins, with two more undecided out of 50. This estimates precision on that sample. It cannot measure missed bugs or prove the labels correct.

| Tracer version | Decided pairs | Labelled likely | 95% range |
|---|---:|---:|---:|
| v1 (first build) | 46 | 24% | 14%-38% |
| v2 (skip changelogs, ignore whitespace and bulk reformats) | 48 | 42% | 29%-56% |
| **v3 (also follow code moved between files)** | **48** | **35%** | **23%-50%** |

The [study notes](study/prereg-and-skips.md) describe the decision to stop tuning at v3. The intervals reflect sampling uncertainty only. By our own recount, close calls could move the v3 number between about 31% and 42%. The original Flask sheets are private, so readers cannot check this table or that range. For your own repo, see [the audit instructions](docs/USAGE.md#check-the-tracer-yourself).

## Did the 2011 midnight effect hold up? A re-test on 9 repos

The project called this a local pre-registration. The [local plan and amendments](study/prereg-and-skips.md) describe PostgreSQL plus eight older, highly starred Python projects. Flask was the pilot. The plan has no independent timestamp. It was added to Git after the results. The amendment time precedes the plan time by three minutes, and two saved reports predate the final 12:30 AM selection note. The exact sequence is uncertain.

According to the notes, the age and shared-history filters followed a star-list review. Five clones failed the Python file threshold and further candidates were screened before cloning. The tracer, bot and file exclusions and committer-date window also changed after the initial plan. The written plan omitted the 20-commit minimum for a window. The pooling code in `0d4cc46` already enforced it on Dec 9 at 11:27 PM ET, before the reported 12:07 AM start of cloning. The plan specified inverse-variance pooling without explicitly choosing between the two models.

Each saved study report used up to 400 candidate fixes and a 30-day settling period. Compare each window with all other hours in that project.

| Pool | Rate ratio | 95% range | Verdict |
|---|---:|---:|---|
| Fixed effect (common ratio) | 1.06 | 0.92-1.22 | not clearly different |
| Random effects (study page headline) | 0.99 | 0.77-1.26 | not clearly different |
| Secondary: 8 AM-noon vs other hours (9 repos) | 0.95 | 0.85-1.06 | not clearly different |

I² was 53%, suggesting variation across projects. The separate Flask pilot gave 1.11 (0.76 to 1.62). Only tensorflow/models had a midnight interval wholly above 1, at 1.63 (1.14 to 2.33). This compares against other hours only. The reminder compares against the whole repo. Multiple comparisons increase false alarms.

PostgreSQL had 19 counted midnight commits and hackingtool had 5. Both stayed outside the primary pool. PostgreSQL's window included 1,255 commits before exclusions, 893 counted. Its window began in August 2026, transformers in September and home-assistant in October. These short windows allow less follow-up.

## Tracer checks you can repeat

The three public sheets show how often an AI reader labelled a sampled link a likely bug origin. One reader can be wrong. The intervals cover sampling uncertainty only. These checks cannot measure missed bugs. See the [study notes](study/prereg-and-skips.md) and [instructions for your own audit](docs/USAGE.md#check-the-tracer-yourself).

Each [audit sheet](study/) records 20 pairs drawn with seed 2029.

| Repo | Labelled likely | 95% range |
|---|---:|---:|
| tensorflow/models | 25% (5/20) | 11%-47% |
| postgres/postgres | 30% (6/20) | 15%-52% |
| huggingface/transformers | 40% (8/20) | 22%-61% |

So the AI reader judged about 1 sampled link in 3 a likely bug origin on these repos. The re-test finds no clear midnight difference in **traced links**. It can't show how often real bugs start at midnight, because we don't know whether the tracer's mistakes vary by hour or in which direction.

## How it works

1. Scan non-merge commit subjects for fix words and filter likely bots and maintenance changes. These rules miss some real fixes.
2. Use a variant of [SZZ](https://www.st.cs.uni-saarland.de/papers/msr2005/?lang=en) to inspect changed lines in the parent using `git blame -w -M -C`. Pure additions, whole-file deletions and rename-only changes give no origin. Only the first 60 changed old lines per file are checked. New reports flag failed diffs, capped files and blame failures. Audit text comes from the fix's parent. It can differ from the attributed origin. Deletion-only commits can count in the denominator even though they add no lines to blame later.
3. Group candidate origins by recorded author hour. Exclude the latest 30 days by author date. With more than 400 possible fixes, the default analysis starts after the newest omitted fix by committer date. Use a larger `--max-fixes` to expand it. Use full clones.
4. Compare each four-hour block with the overall rate using 95% Wilson intervals. Fewer than 20 commits means too little data. The hourly high-rate check adjusts for 24 comparisons. The report's “later needed a fix” label means a traced link.
5. Estimate rates separately from size bands and author mix using other hours. Authors with fewer than 20 outside commits share a rate. These comparisons give context. Neither changes the raw alert threshold.

**Changes since the saved study.** New reports skip Git's standard quoted revert subjects when looking for fixes and ignore submodule pointers when counting lines. They also skip fewer commits as formatting: a subject that only mentions `black` or `prettier` is now kept unless it describes running or applying them. The effect of these changes on the saved results is UNVERIFIED. The saved results have not been recalculated. Fix words are English. A subject like `fix: 修复崩溃` matches, while `修复崩溃` alone does not. Co-author trailers do not add extra observations.

**A pattern, not a cause.** Late-night commits can differ in other ways too, such as deadline rushes. The size and author checks cover two of those, not all of them.

**People.** Use `--anon` before you share a report. A per-person rate is easy to misread as a judgement of that person.

**Clock limits.** A commit made on a server set to UTC records UTC. Hours use the recorded author time. Days between commits in the examples use committer timestamps. Squashes and rebases can alter timestamps. In the saved study, 402 transformers and 214 home-assistant commits matched the GitHub committer and UTC heuristic. The author's local hour may differ.

**Reminder.** A matching personal profile with at least 20 commits in the block takes priority. Otherwise the hook uses the repo rate. Only the top five contributors by commit count are profiled by default. Use `--people 0` for repo-only checks. `--strict` can block commits. A missing or unreadable cache skips the hook check.

[Full command guide](docs/USAGE.md) · [Study inputs and reproduction](study/)

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

The tests include throwaway repos with exact timestamps, unusual filenames, large edits, empty histories and damaged caches. Allow several minutes, especially on Windows or a mounted drive. The [workflow](.github/workflows/tests.yml) targets Python 3.9 through 3.13.

## Credits and AI use

Built by Jayden Ling for GenHacks Open 2026. The first commit is dated Dec 9, 2026. Anthropic Claude proposed the idea, wrote most of the code, tests and documentation, ran the study and labelled the samples. OpenAI Codex tested the tool, fixed bugs, added saved-report replay and revised the documentation. Circadian uses Python's standard library and Git. It needs no AI service to run.

[MIT License](LICENSE)
