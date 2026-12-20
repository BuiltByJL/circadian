# Pre-registration and skip log

**Read this first.** These notes were written in our private project notes (a `decisions.md` log and `prereg.md`), which are not under version control. They were copied into a private local commit on Dec 11, 2026, after the results (Dec 10, about 1:05 AM). So every time below is self-reported. There is no outside timestamp. Treat this as our own record, not as proof.

The notes below retain the reported times. Personal messages and machine details have been redacted and some wording has been edited. Paths like `runs/replication/...` and `demo-repos/` point to the private notes folder, not to this repo. The star-list files and run logs they name are not published (the logs hold local file paths, and the star lists hold GitHub account details). The per-repo results are in [`repos/`](repos/).

One thing a careful reader will spot: Amendment 1 is stamped 11:17 PM, three minutes before the 11:20 PM stamp on the rules it amends. Both stamps were typed by hand. The notes don't say which one is off. What the notes do say: the star list was read at 11:15-11:16 PM, the amendment was made after reading it, and both came before any clone or result.

---

### PRE-REGISTRATION (written Dec 9, 2026, 11:20 PM ET, before any result)
- **Primary question:** are commits made midnight-4 AM (author's local clock) more likely to later need a fix than commits made at other hours? Measure: the ratio of the midnight-4 AM rate to the rate for all other hours, per repo, with a 95% interval, and pooled across repos (inverse-variance on the log ratio).
- **Secondary:** the same ratio for 8 AM-noon (2011 found 7 AM-noon less buggy; our blocks start at 8).
- **Repos:** (a) PostgreSQL (github.com/postgres/postgres): one of the two 2011 projects. Linux is left out because its history is too big for this Mac. (b) The 8 most-starred GitHub repositories whose primary language is Python, per GitHub search `language:Python sort:stars` read on the day of cloning. Skip: lists, tutorials, courses and book repos (the description says list/awesome/tutorial/course/interview/book, or under half of the tracked files are `.py`), any repo whose clone is over 2 GB, and Flask. Take the next one down until 8 are in. Every skip is logged with its reason.
- **Flask** is the pilot. It is shown separately and is not in the pooled number, because it was picked before this rule existed.
- **Fixed settings, same for every repo:** `report --max-fixes 400 --anon --json` (newest 400 fix commits traced), default 30-day settle window, default fix-word list. No per-repo tuning.
- **Reporting:** every repo goes in the table, including ones with too little data. No repo is dropped after its result is seen.

### PRE-REGISTRATION AMENDMENT 1 (Dec 9, 2026, 11:17 PM ET, before any clone or result)
The project used the GitHub star list (metadata only: names, stars, size, created date; `api.github.com/search/repositories`, 11:15 PM). The plain rule picks mostly repos made in 2024-2026 by AI-agent projects: short histories, many commits written by AI agents, so the hour of day says little about a human working late. Changes, made before any data:
- Add: the repo must have been **created before Dec 9, 2021** (5+ years of history).
- Add: skip a repo that shares most of its history with one already picked (a fork). The higher-starred one stays.
- Everything else in the rule is unchanged.
Applying it (star list read 11:16 PM): skipped as lists, tutorials, books, interview prep or link collections: public-apis, free-programming-books, system-design-primer, awesome-python, project-based-learning, HelloGitHub. Skipped as a fork of a picked repo: ytdl-org/youtube-dl (yt-dlp forked from it). **Picked, in star order:** TheAlgorithms/Python, yt-dlp/yt-dlp, huggingface/transformers, sherlock-project/sherlock, pytorch/pytorch, fastapi/fastapi, nvbn/thefuck, 3b1b/manim. Plus postgres/postgres. GitHub's listed sizes: about 17, 64, 579, 18, 1738, 58, 3, 75 and 820 MB, so about 3.4 GB in all (UNVERIFIED until cloned). The "under half `.py` files" skip check runs after cloning and is logged.

### APPLYING THE RULE ON CLONING DAY (logged in decisions.md before each report ran; added to this page afterwards)
12:07 AM. Cloning into `demo-repos/`, full history, one at a time. The "clone over 2 GB" and "under half `.py` files" skip checks run after each clone and are logged here before any report runs.

> Note added Dec 19, 2026: the saved files show this was not fully true. The thefuck and TheAlgorithms/Python reports were made at 12:27 and 12:28 AM, before the 12:30 AM entry below. Their own skip checks are listed above that entry. These times are self-reported, and the exact order is uncertain.

- 12:10 AM skip check: **sherlock-project/sherlock skipped**: only 17 of 56 tracked files (30%) are `.py`, under the pre-registered half. No report was run on it. The star list wasn't saved last night, so it was re-read (`runs/replication/starlist-2026-12-10.json`, 12:10 AM, GitHub search API, metadata only). The order matches Amendment 1. Next eligible below 3b1b/manim (#39): odysseus-dev/odysseus (#40) created 2026, skip; **PaddlePaddle/PaddleOCR (#41, created 2020)** replaces sherlock, if it passes the 2 GB and `.py` checks; otherwise home-assistant/core (#42).
- Passed `.py` check: thefuck 95%, TheAlgorithms/Python 93%.
- 12:12 AM skip check: **fastapi/fastapi skipped**: 1,239 of 3,298 tracked files (38%) are `.py` (most of the rest are translated docs). The rule says "under half", so it is applied as written, not bent after the fact. No report was run. Next eligible: **home-assistant/core (#42, created 2013)**, then django/django (#43) if needed.
- Passed `.py` check: yt-dlp 91%, manim 64%.
- 12:14 AM: all 9 cloned (clone log `runs/replication/clone.log`). Checks: transformers passes (83% `.py`, .git 611 MB). postgres is exempt from the `.py` check (it is the 2011 replication target, rule (a)); .git 870 MB. **pytorch/pytorch skipped**: 22% `.py` (mostly C++), under half. No report run on it. Next eligible after home-assistant/core: django/django (#43, created 2012). So the 3 replacements, in star order, are PaddleOCR, home-assistant/core, django, each still subject to the 2 GB and `.py` checks.
- 12:30 AM: **PaddleOCR skipped** (593/2,458 = 24% `.py`) and **django skipped** (2,943/7,105 = 41%). home-assistant/core passes (67%, .git 1.0 GB). From here the `.py` share is checked from GitHub's file list (git trees API, default branch; same count as `git ls-files`) BEFORE cloning. The list was re-read with `created:<2021-12-09` added to the search, which gives the same order with younger repos already removed (`runs/replication/starlist-old-2026-12-10.json`). Checks for #19-28 in `runs/replication/precheck-2026-12-10.txt`: skipped devops-exercises (interview, 5%), funNLP (list/book, 1%), PayloadsAllTheThings (list, 2%), d2l-zh (2%), 30-Days-Of-Python (8%), python/cpython (41%). **Picked: Z4nzu/hackingtool (#23, 68%) and tensorflow/models (#26, 67%).** That completes 8 Python repos + postgres.
- Final repo set: TheAlgorithms/Python, yt-dlp, transformers, thefuck, manim, home-assistant/core, hackingtool, tensorflow/models, + postgres/postgres.


### CHANGES AFTER THE PRE-REGISTRATION (quoted from decisions.md, in time order)
These all came before any re-test repo was run, and applied to every repo the same way. Git commit times for the code changes are in this repo's history (`git log`).

From "2026-12-09 11:35 PM: Opus review fixes" (code `92a2981`, `bcd282c`, committed 11:32 PM):
> - Biggest change: commits that touch only docs/lock/data files (1,405) and bot commits (150) are now left out of the hour counts, because the tracer can never mark them as needing a fix. Before, they counted as "clean" and pulled the average down.
>
> - The pre-registration was written before this fix, but no replication repo has been cloned or run, so the fix applies to all of them equally. The replication will use code `bcd282c` or later, recorded per run.

From "2026-12-09 11:47 PM: Hand-check #1" (tracer v2, code `db104bb`, `8899bea`):
> - Response (tracer v2), made BEFORE any replication repo is run, so it applies to all of them equally (pre-registration amendment 2): (1) skip changelog/news/history/authors files with no extension; (2) blame ignoring whitespace (`-w`) and skip bulk-format commits as origins (`--ignore-rev` for commits whose message says reformat/black/isort/prettier/autoformat), and honour a repo's `.git-blame-ignore-revs`; (3) don't count docs/typing/mypy/deprecation/wording "fixes" as bug fixes.

From "2026-12-09 11:55 PM: Hand-check #2 (tracer v2) and one last change" (tracer v3, code `720a9f4`, `8629c0a`):
> - Top remaining error: code that was only moved or split (8 of 28). Change v3: blame with `-M -C` so moved and copied lines are traced to whoever first wrote them.
>
> - **Stop rule (set now):** v3 is the LAST tracer change before the replication. Hand-check #3 (new seed 2028, fresh labeller) gives the accuracy number that gets reported, whatever it is. No more tuning after that.

### NOTES WRITTEN WITH THE RESULT (quoted from decisions.md, "Dec 10, 2026, ~1:05 AM: REPLICATION RESULT")
> - Honest notes: (1) PostgreSQL, the 2011 repo, didn't reach 20 midnight commits because the fixed `--max-fixes 400` covers only its newest ~1,255 commits. A full-history PostgreSQL run would be exploratory (not pre-registered) and was NOT run. (2) The 20-commit minimum is the tool's standing rule, not written in the pre-registration. (3) 9 per-repo tests: one "riskier" can appear by chance.
>
> - Extra, NOT pre-registered (added after the results, to answer "is the tracer right on these repos?"): blind hand-check of 20 random pairs (seed 2029) on tensorflow/models (the only positive), postgres (2011 repo, C code) and transformers. Labelled by fresh Claude readers.
