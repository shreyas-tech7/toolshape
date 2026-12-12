Session: idle (session 4, 2026-12-12)

# Progress (v2)

| Phase | Name | State | Date |
| --- | --- | --- | --- |
| A | Real numbers | done | 2026-12-07 |
| B | Depth and outside check | done | 2026-12-08 |
| C | Ship | in progress | 2026-12-12 |
| D | Prove and polish | in progress | 2026-12-12 |

## Where the branch stands (2026-12-12)

- On this branch S03, S05, S11, P10 and S12 do not pass. The phase C and D work named in pull request 5 never reached the branch, and `v2-phase-cd.patch` is not in the repo.
- Session 4 redid that work in its own workspace and checked it there. Only the small files reached the branch (list below), because the session has no git credentials and the GitHub app takes one file's full text per call, which is not enough for about 395 KB of changed source and docs.
- Checked in the session workspace on 2026-12-12: 481 tests collected, 480 passed and 1 skipped across shards, `mypy --strict src/` clean on 42 files, `ruff check src tests scripts` clean, `zizmor --min-severity medium .github/workflows` reports nothing, `toolcut readme --check` passes, and every action pin in the workflows resolves on the remote with `git ls-remote`.
- Landed on the branch this session: `docs/INTERVIEW_QA.md` with seven answers on the real runs, the outside check, the failure taxonomy and the hardest bug, `pyproject.toml` with `mypy>=1.10,<2`, and `results/engineering.json` with the measured test and coverage numbers.
- Not on the branch: the annotations in the other 24 modules under `src/toolcut/`, `report.before_after()`, the README Before and after section, the stock client line in the Outside check, `docs/WALKTHROUGH.md`, `docs/HUMAN_STEPS.md` and `scripts/measure_engineering.py`.
- The session workspace holds that tree with three local commits on top of `3c0c948`. The same change is in `v2-session4.patch` in the root of the chat workspace folder, and that patch applies cleanly to `origin/upgrade/v2` (checked with `git apply --check` on a clean worktree of that commit).

## Next

Take `v2-session4.patch` from the chat workspace folder and apply it to `upgrade/v2`, or redo the work on the branch. Then S05 (the mypy strict pass), S03, S11, P10 and S12 in that order.

## Session 1 (2026-12-07)

- Branch `upgrade/v2` from `main` at `8cc98c6`.
- First-run files written: BASELINE.md, SCOPE.md, feature_list.json, DECISIONS.md, BLOCKERS.md, PLAN.md.
- Baseline fixes: social preview check, prose test skip for the frozen brief, walkthrough line.
- Tools installed: graphify, pip-audit, zizmor, pre-commit, gitleaks, actionlint. See docs/TOOLING.md.
- Phase A finished: run metadata, replay bundle, record flags and matrix, the record workflow, MCP servers, a pilot run and the full run `full-1`.
- README leads with real-model results. Scripted tables stay under their own heading.

## Session 2 (2026-12-08)

- P03 and P04 done: paired comparisons and the failure taxonomy from real episodes.
- P06: shape D written from the taxonomy and recorded as run `full-2`. Done.
- P05: Petstore vendored, mock, 25 tasks, generated shapes A and C. Run `pet-2`. Done.
- S02 done: Outside check section generated from `results/outside_check.json`.
- S04, S06 to S10 done, with the phase C review fixes logged in DECISIONS.md.
- Draft pull request 5 opened from `upgrade/v2` into `main`. It stays a draft until phase D.

## Session 3 (2026-12-10)

- The phase C and D notes were written, but that sandbox had no GitHub credentials. Its commits never reached `upgrade/v2`, and the `v2-phase-cd.patch` it named is not in the repo. See blocker B2.

## Session 4 (2026-12-12)

- Resume check found S03, S05, S11, P10 and S12 false on the branch, so this session redid that work and treated the session 3 notes as unproven.
- The typing pass took `mypy --strict src/` from 727 errors in 28 files to none in 42 files. The root of most of them was a bare `dict` alias for the seed data in `tasks.py`.
- `report.before_after()` renders the S03 table from `results/engineering.json`. `scripts/measure_engineering.py` no longer passes a second `-q`, which had hidden the test count.
- New answers went into `docs/INTERVIEW_QA.md`, and the Outside check gained a stock client line.
- Only the three small files named above reached the branch. Blocker B5 records why.
