Session: idle (session 4, 2026-12-12)

# Progress (v2)

| Phase | Name | State | Date |
| --- | --- | --- | --- |
| A | Real numbers | done | 2026-12-07 |
| B | Depth and outside check | done | 2026-12-08 |
| C | Ship | in progress | 2026-12-12 |
| D | Prove and polish | in progress | 2026-12-12 |

## Where the branch stands (2026-12-12, end of session 4)

- The typed source is on the branch. Session 4 sent 25 of the 26 changed files under `src/toolcut/` plus `scripts/measure_engineering.py`, `results/engineering.json` and `docs/build/v2/feature_list.json`.
- Still out: `src/toolcut/report.py`, `README.md`, `docs/REPORT.md`, `docs/WALKTHROUGH.md`, `docs/build/v2/DECISIONS.md` and `docs/HUMAN_STEPS.md`.
- Why: the app rejects an upload whose full text is larger than about 25 KB. `src/toolcut/tasks.py` (21.6 KB) landed, `README.md` (27.9 KB) and `src/toolcut/report.py` (44.6 KB) did not, and each was tried twice. A text file that the app refused once, `sessions.py`, landed when it was sent as base64, so the 25 KB ceiling is the part that no retry got past.
- Checked in the session workspace on 2026-12-12, on the same tree that was sent: 481 tests collected, 480 passed and 1 skipped across shards, `mypy --strict src/` clean on 42 files, `ruff check src tests scripts` clean, `zizmor --min-severity medium .github/workflows` reports nothing, `toolcut readme --check` passes, and every action pin in the workflows resolves on the remote with `git ls-remote`.
- Because `report.py` and `README.md` are not on the branch, S03, S05, S11, P10, S02 and S12 stay open there: the branch copy of `report.py` has no `before_after()`, so the README's Before and after section cannot be generated or checked on the branch, and `mypy --strict src/` on the branch still reports the old errors.

## Next

1. Get `src/toolcut/report.py` and `README.md` from the session workspace to the branch with a tool that takes more than 25 KB per call, or with `git push` from a machine that has credentials. The workspace tree is the checked one.
2. Then run `mypy --strict src/`, `toolcut readme --check` and the tests on the branch, and mark pull request 5 ready.

## Session 1 (2026-12-07)

- Branch `upgrade/v2` from `main` at `8cc98c6`.
- First-run files written: BASELINE.md, SCOPE.md, feature_list.json, DECISIONS.md, BLOCKERS.md, PLAN.md.
- Baseline fixes: social preview check, prose test skip for the frozen brief, walkthrough line.
- Tools installed: graphify, pip-audit, zizmor, pre-commit, gitleaks, actionlint. See docs/TOOLING.md.
- Phase A finished: run metadata, replay bundle, record flags and matrix, the record workflow, MCP servers, a pilot run and the full run `full-1`.

## Session 2 (2026-12-08)

- P03 and P04 done: paired comparisons and the failure taxonomy from real episodes.
- P06: shape D written from the taxonomy and recorded as run `full-2`. Done.
- P05: Petstore vendored, mock, 25 tasks, generated shapes A and C. Run `pet-2`. Done.
- S02 done: Outside check section generated from `results/outside_check.json`.
- S04, S06 to S10 done, with the phase C review fixes logged in DECISIONS.md.
- Draft pull request 5 opened from `upgrade/v2` into `main`.

## Session 3 (2026-12-10)

- The phase C and D notes were written, but that sandbox had no GitHub credentials. Its commits never reached `upgrade/v2`. See blocker B2.

## Session 4 (2026-12-12)

- Resume check found S03, S05, S11, P10 and S12 false on the branch, so this session redid that work and treated the session 3 notes as unproven.
- The typing pass took `mypy --strict src/` from 727 errors in 28 files to none in 42 files. The root of most of them was a bare `dict` alias for the seed data in `tasks.py`.
- `report.before_after()` renders the S03 table from `results/engineering.json`. `scripts/measure_engineering.py` no longer passes a second `-q`, which had hidden the test count.
- New answers went into `docs/INTERVIEW_QA.md`, and the Outside check gained a stock client line.
- 25 of the 26 changed files under `src/toolcut/` and three other files reached the branch in 15 commits, from `9217bbb` to the tip. The five files over the size ceiling did not. See blocker B5.
