# Circadian

**What time of day does your repo write its bugs?**

Circadian reads a git repository's own history and finds the hours when code was written that later needed a fix. It draws a 24-hour clock of the results and can warn you before a commit at one of your riskier hours.

In 2011, Eyolfson, Tan and Lam studied the Linux kernel and PostgreSQL. They found that commits made between midnight and 4 AM were buggier than commits made at other times ("Do Time of Day and Developer Experience Affect Commit Bugginess?", MSR 2011). The paper suggests a tool that warns developers about risky times. Circadian is a small, open version of that idea that you can point at your own repository.

- Pure Python standard library plus the `git` command. No installs, no AI model, no network calls, no data leaves your machine.
- Works on any local git repository with full history.

## Quick start

```bash
git clone <this repo> && cd circadian
python3 -m circadian report /path/to/some/repo      # writes circadian-<repo>.html
python3 -m circadian install-hook /path/to/some/repo # optional: warn-only pre-commit nudge
```

Open the HTML file in a browser. Hover over a wedge to see the exact numbers.

## How it works

1. **Find fix commits.** These are commits whose message looks like a bug fix ("fix", "bug", "crash", "regression"...). Typo, docs and lint fixes are skipped.
2. **Trace back with `git blame`** (the SZZ method, Śliwerski, Zimmermann and Zeller, 2005). Every line a fix deleted or changed existed in the fix's parent commit. `git blame` on that parent shows which earlier commit wrote each of those lines. Those earlier commits are counted as *later needed a fix*.
3. **Group by the author's local hour.** The hour comes from the timestamp on the author's own clock, not UTC.
4. **Be honest about uncertainty.**
   - Each hour and each 4-hour block gets a 95% Wilson confidence interval.
   - A block is called *riskier* or *safer* only when its whole interval sits above or below the repo average.
   - Hours with fewer than 20 commits are hatched and treated as "too little data".
   - Commits from the last 30 days are left out, because their bugs may not have been found yet.
5. **Per person.** Each top committer is compared with their own average, because people keep different hours.

`circadian check` reads the saved profile from `.git/circadian.json`. If the current hour falls in a block that is clearly riskier for you (or for the repo), it prints a short nudge: re-read the diff, run the tests, or park the change until morning. It never blocks a commit unless you install the hook with `--strict`.

## Commands

| Command | What it does |
|---|---|
| `report [repo] [-o out.html] [--since 2020-01-01] [--max-fixes 400] [--settle-days 30] [--people 5] [--anon] [--json out.json]` | Analyse a repo and write the HTML report. Also caches the profile in `.git/`. |
| `check [repo] [--hour H] [--strict] [-v]` | Warn if now (or hour H) is a risky hour. Used by the hook. |
| `install-hook [repo] [--strict] [--force]` | Add the pre-commit nudge. Never overwrites an existing hook unless you pass `--force`. |

## Limits (read these)

- **A pattern, not a cause.** Late-night commits may differ in other ways too: deadline rushes, different people, bigger changes.
- **SZZ is a heuristic.** Some "fix" commits aren't bug fixes, some bugs are never fixed or never called a fix, and blame can point at a commit that only moved a line. `-w` ignores whitespace-only changes. Bot commits (pre-commit.ci, dependabot) and typo, docs and format fixes are skipped. Fixes that only rename or delete a file don't blame anything.
- **Commit size.** Big commits touch more lines, so fixes land on them more often. The report shows what commit size alone would predict for each block, so you can see whether size explains a difference.
- **Time zones are only as good as the author's clock.** A commit made on a server set to UTC records UTC.
- **Rebases and squashes rewrite times.** Repos that squash every pull request show merge times, not writing times.
- Only the newest `--max-fixes` fix commits are traced (default 400), to keep it fast. When some fixes are left out, the stats only cover commits since the oldest traced fix, so old and new commits get the same chance to be caught. Use `--max-fixes 100000` to trace everything.
- Files git can't blame (for example, a configured `blame.ignoreRevsFile` that doesn't exist) are counted and shown in the report, never silently dropped. Shallow and partial clones can't be traced fully.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

The tests build small throwaway git repos with exact commit times. They check, for example, that a bug written at 2 AM and fixed at noon is blamed on the 2 AM commit, that filenames with spaces, quotes and accents are traced, and that a broken cache never blocks a commit (29 tests).

`demo/make_synthetic_repo.py` builds a **synthetic** repo with a planted late-night pattern. Use it to see the chart work. Its numbers are invented and are not findings about real developers.

## Credits and AI use

- Method: Śliwerski, Zimmermann & Zeller, "When Do Changes Induce Fixes?" (MSR 2005). Question: Eyolfson, Tan & Lam (MSR 2011). All code here is original; no code was copied from other SZZ projects.
- Built by Jayden Ling for GenHacks Open 2026. AI coding assistants (Anthropic's Claude) helped write the code, tests and docs.

MIT License.
