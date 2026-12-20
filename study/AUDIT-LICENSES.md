# Before publishing the three audit sheets

**Redistribution clearance is UNVERIFIED.** Each saved sheet includes source lines and diffs from another project. Circadian's MIT license does not relicense that code. The links below show current upstream terms. The licenses and notices at the sampled revisions remain UNVERIFIED.

| Saved sheet | Upstream license and scope |
|---|---|
| [tensorflow/models](audits/audit-tensorflow__models-labelled-claude.md) | The [TensorFlow Models license](https://raw.githubusercontent.com/tensorflow/models/master/LICENSE) lists Apache License 2.0 for both sampled directories, `official/` and `research/`. |
| [huggingface/transformers](audits/audit-huggingface__transformers-labelled-claude.md) | The [Transformers license](https://raw.githubusercontent.com/huggingface/transformers/main/LICENSE) lists Apache License 2.0. The sheet covers `src/`, `tests/` and `utils/`. |
| [postgres/postgres](audits/audit-postgres__postgres-labelled-claude.md) | The [PostgreSQL License](https://www.postgresql.org/about/licence/) applies at project level. Pair 4 also needs a separate check. The current [src/port/getopt_long.c header](https://raw.githubusercontent.com/postgres/postgres/master/src/port/getopt_long.c) has BSD 3-Clause terms. |

## Release checklist

1. For each pair, check the file at the fix and its parent. The quoted old text comes from the parent. Check the attributed origin too, including any moved code. Record the applicable headers, third-party terms and notices. Review subjects, filenames and diffs for sensitive information.
2. For Apache code, supply the [full license](https://www.apache.org/licenses/LICENSE-2.0.txt). Under section 4, preserve applicable copyright, patent, trademark and attribution notices. Include relevant upstream `NOTICE` credits if present. Prominently mark changes to modified files. Identify the excerpts and added annotations.
3. For PostgreSQL code, include the complete [COPYRIGHT](https://raw.githubusercontent.com/postgres/postgres/master/COPYRIGHT) with both copyright notices, permission and both disclaimers in every copy.
4. For the BSD file, retain its copyright notices, conditions and disclaimer with the source. Reproduce these in accompanying materials for binary distributions. Do not imply university or contributor endorsement without prior written permission.

Include the required texts with the release. Links alone do not supply those texts. Resolve any unclear permissions with the rights holders before sharing the sheets.
