# The 9-repo re-test: the evidence

This folder holds the inputs behind the re-test in the main [README](../README.md#did-the-2011-midnight-effect-hold-up-a-re-test-on-9-repos). With it you can recompute every pooled number yourself, using this repo's own code.

**Honest limit first.** These files first appear in the supplied history on Dec 19, 2026 (`3dda518`). The reported private Dec 11 commit is UNVERIFIED. The times in the pre-registration are from our own notes. There is no outside timestamp, so they are self-reported. Read [`prereg-and-skips.md`](prereg-and-skips.md) with that in mind.

## What's here

| File | What it is |
|---|---|
| [`prereg-and-skips.md`](prereg-and-skips.md) | The pre-registration, its amendment, the cloning-day skip log, and the changes made after the rules were written. Personal details were redacted and wording edited here and in the archived HTML. |
| `repos/*.json` | The 9 per-repo results, written by `report --max-fixes 400 --anon --json`. No names or emails: the `people` object is empty in every file. |
| `pilot/flask.json` | The Flask pilot (`report --max-fixes 100000 --anon --json`). Shown, never pooled. |
| `pilot/flask-2026-12-19.json` | The same Flask run repeated on Dec 19, 2026 at Flask commit `49943b5a9441`, with two extra counts the pilot file lacks. Not pooled. |
| `study-2026-12-10.html`, `.json` | The study page and its numbers, from Dec 10. The HTML title and caveat have been updated. The numbers are unchanged. |
| `audits/*.md` | The extra tracer hand-checks (20 random pairs each, seed 2029) for tensorflow/models, postgres and transformers. Labelled by Claude, an AI reader, not a human. Not pre-registered. One internal path in the tensorflow/models sheet is redacted. |

## Recompute the pooled numbers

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

Upstream licenses for all three sheets are in [audits/THIRD-PARTY-NOTICES.md](audits/THIRD-PARTY-NOTICES.md). Their excerpts come from each fix's parent, even where the archived label says origin. Re-score the sheets from the top folder.

```bash
python3 -m circadian audit-score study/audits/audit-tensorflow__models-labelled-claude.md
python3 -m circadian audit-score study/audits/audit-postgres__postgres-labelled-claude.md
python3 -m circadian audit-score study/audits/audit-huggingface__transformers-labelled-claude.md
```

That gives 5/20 = 25% (11%-47%). postgres gives 6/20 = 30% (15%-52%), transformers 8/20 = 40% (22%-61%).

## Re-run a repo from scratch

Try the current CLI with the synthetic history from the [optional demo](../README.md#optional-synthetic-demo). Run this from the Circadian top folder.

```bash
python3 -m circadian report ../circadian-synthetic --as-of 2026-12-10 --max-fixes 400 --anon --no-cache --json synthetic-check.json -o circadian-synthetic-check.html
```

For a study project, substitute a full clone at the chosen revision and change the output names. The revisions below are reported run settings. The saved aggregates do not establish them independently. The reported study code was `a27ca09`. The pilot used a different fix limit of 100000.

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

With the current CLI, `--as-of 2026-12-10` anchors the 30-day settling period at midnight UTC. It applies to author timestamps. It does not rewind Git or remove later fixes. Pin the revision separately. The date here is an example. The saved `made` timestamps lack a UTC offset and do not establish the exact cutoff. Older versions lack this flag.

Use the saved inputs above for the published estimates. Fresh upstream reruns and exact historical cutoffs are UNVERIFIED. New reports also handle quoted revert subjects, submodule pointers and commit subjects that mention `black` or `prettier` differently. No saved result has been recalculated.
