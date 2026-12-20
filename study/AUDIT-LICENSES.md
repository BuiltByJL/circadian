# Licences for the three audit sheets

**Done on 2026-12-19.** Every quoted file was checked at the exact upstream version it quotes (the commit just before each fix). The full license texts, copyright lines and the BSD terms for pair 4 of the PostgreSQL sheet are in [audits/THIRD-PARTY-NOTICES.md](audits/THIRD-PARTY-NOTICES.md). Each sheet links to that file at the top.

- [tensorflow/models sheet](audits/audit-tensorflow__models-labelled-claude.md): Apache License 2.0
- [huggingface/transformers sheet](audits/audit-huggingface__transformers-labelled-claude.md): Apache License 2.0
- [postgres/postgres sheet](audits/audit-postgres__postgres-labelled-claude.md): PostgreSQL License, plus BSD terms for `src/port/getopt_long.c`

Keep THIRD-PARTY-NOTICES.md next to the sheets in any copy. If a sheet is regenerated with new pairs, check those files the same way: `study/audits/` holds the result, not the checker.
