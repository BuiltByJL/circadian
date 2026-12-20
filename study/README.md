# The 9-repo re-test: the evidence

This folder holds the inputs behind the re-test in the main [README](../README.md#did-the-2011-midnight-effect-hold-up-a-re-test-on-9-repos). With it you can recompute every pooled number yourself, using this repo's own code.

**Honest limit first.** The first local commit of these files was on Dec 11, 2026, after the results (Dec 10). Only the redacted version is in the public history. The times in the pre-registration are from our own notes. There is no outside timestamp, so they are self-reported. Read [`prereg-and-skips.md`](prereg-and-skips.md) with that in mind.

## What's here

| File | What it is |
|---|---|
| [`prereg-and-skips.md`](prereg-and-skips.md) | The pre-registration, its amendment, the cloning-day skip log, and the changes made after the rules were written. Personal details were redacted and wording edited here and in the archived HTML. |
| `repos/*.json` | The 9 per-repo results, written by `report --max-fixes 400 --anon --json`. No names or emails: the `people` object is empty in every file. |
| `pilot/flask.json` | The Flask pilot (`report --max-fixes 100000 --anon --json`). Shown, never pooled. |
| `pilot/flask-2026-12-19.json` | The same Flask run repeated on Dec 19, 2026 at Flask commit `49943b5a9441`, with two extra counts the pilot file lacks. Not pooled. |
| `study-2026-12-10.html`, `.json` | The study page and its numbers, from Dec 10. The HTML title and caveat have been updated. The numbers are unchanged. |
| `audits/*.md` | The extra tracer hand-checks (20 random pairs each, seed 2029) for tensorflow/models, postgres and transformers. Labelled by Claude, an AI reader, not a human. Not pre-registered. One internal path in the tensorflow/models sheet is redacted. |

## Recompute the pooled numbers (about 1 second)

From the repo's top folder (the one with `circadian/` inside):

```bash
python3 -m circadian replicate \
    study/repos/TheAlgorithms__Python.json study/repos/yt-dlp__yt-dlp.json \
    study/repos/huggingface__transformers.json study/repos/nvbn__thefuck.json \
    study/repos/3b1b__manim.json study/repos/home-assistant__core.json \
    study/repos/Z4nzu__hackingtool.json study/repos/tensorflow__models.json \
    study/repos/postgres__postgres.json \
    --pilot study/pilot/flask.json -o study-check.html --json study-check.json
```

It prints both models. The last decimal places in the JSON can vary across systems. Compare the rounded results below. The random-effects lines are

```
  primary (midnight-4 AM): 0.99 [0.77, 1.26] over 7 repos (random effects)
  secondary (8 AM-noon): 0.95 [0.85, 1.06] over 9 repos (random effects)
```

To inspect both estimates in the JSON, run

```bash
python3 -c "import json; w=json.load(open('study-check.json'))['windows']
for k in ('primary','secondary'):
    p=w[k]['pooled']
    for m in ('fixed','random'): print(k, m, '%.2f (%.2f-%.2f)' % (p[m]['rr'], p[m]['low'], p[m]['high']))
    print(k, 'I2 %.0f%%' % p['i2'])"
```

You should get primary fixed **1.06 (0.92-1.22)**, random **0.99 (0.77-1.26)**, I² 53%, and secondary **0.95 (0.85-1.06)** both ways. Changing the input order changes the row order.

Re-score a hand-check sheet:

```bash
python3 -m circadian audit-score study/audits/audit-tensorflow__models-labelled-claude.md
```

That gives 5/20 = 25% (11%-47%). postgres gives 6/20 = 30% (15%-52%), transformers 8/20 = 40% (22%-61%).

## Re-run a repo from scratch

Each per-repo file came from Circadian commit `a27ca09` with the same command for every repo:

```bash
python3 -m circadian report <clone> --max-fixes 400 --anon --json <repo>.json
```

| Repo | Commit it was run on |
|---|---|
| TheAlgorithms/Python | `9059f70e80e3` |
| yt-dlp/yt-dlp | `518fb6b14ace` |
| huggingface/transformers | `9b339312c742` |
| nvbn/thefuck | `c7e7e1d884d3` |
| 3b1b/manim | `fafa083a4fb2` |
| home-assistant/core | `24dd2cc34ea6` |
| Z4nzu/hackingtool | `0bd4a71553e6` |
| tensorflow/models | `bdd08ddf6f23` |
| postgres/postgres | `316196181dd2` |
| Flask (pilot, Circadian `fb3b902`) | `49943b5a` |

Clone with full history and check out that commit first. Results also depend on the day you run it, because commits from the last 30 days are left out. We have not re-run the 9 repos from scratch since Dec 10 (UNVERIFIED that a fresh run matches byte for byte).

For the historical tracer, use the commits above. The current version also handles UTC dates on older Python versions, unusual Git records and formatter names in ordinary subjects. The saved study inputs remain unchanged.
