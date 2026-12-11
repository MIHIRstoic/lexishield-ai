# Copilot Instructions

## Context hygiene
1. Write code to files, never into chat.
2. Never read a file you just wrote.
3. Read narrowly; never cat a file over 100 lines.
4. Never print a whole JSON response.
5. One file per tool call.
6. Summarise, then forget.
7. Do not restate this document or narrate action.
8. Do not re-derive constants.
9. Cap exploration at three calls.

## Long-run safety
1. Commit every phase with `git add -A && git commit -m "P<n>: <what>"`.
2. Every gate is idempotent.
3. No phase depends on conversation memory.
4. Write the next action before stopping.
5. If a tool call fails twice, stop and record the exact error.
6. Never claim an unrun check.
7. Finish and commit before turn or time limits.

## Exact strings and numbers
`classifier_used` = `keyword-fallback` | `zero-shot (facebook/bart-large-mnli)` · risk levels lowercase `low|medium|high|critical` · tiers `76/51/26/0` · weights `0.25/0.5/0.75/1.0` · score = `weight × confidence × 100` (1 dp) · document = severity-weighted mean **+4.0** if any CRITICAL · ids `clause_001`… dense, 3-padded · domain gate `0.35` · clause gate `0.25` · snippet **120** chars · 404s `Contract with id=<id> not found.` / `Clause with id=<id> not found.` / `Risk with id=<id> not found.` · footer `© 2026 LexiShield AI • Final Year Project Demo` · mock user `Alex Rivera` / `alex.rivera@legaltech.io` / `mock_token_2026`.

## Write scope
Frontend → `frontend/`. Backend → `app/{main,core,models,schemas,crud,api}`, `alembic/`, `tests/{api,crud}`. AIML → `app/aiml/`, `tests/aiml/`, `samples/`. Risk → `app/risk/`, `tests/risk/`.
