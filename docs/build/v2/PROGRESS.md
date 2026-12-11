Session: idle (session 3, 2026-12-10)

# Progress (v2)

| Phase | Name | State | Date |
| --- | --- | --- | --- |
| A | Real numbers | done | 2026-12-07 |
| B | Depth and outside check | done | 2026-12-08 |
| C | Ship | done | 2026-12-10 |
| D | Prove and polish | done | 2026-12-10 |

## Session 1 (2026-12-07)

- Branch `upgrade/v2` from `main` at `8cc98c6`.
- First-run files written: BASELINE.md, SCOPE.md, feature_list.json, DECISIONS.md, BLOCKERS.md, PLAN.md.
- Baseline fixes: social preview check, prose test skip for the frozen brief, walkthrough line.
- Tools installed: graphify, pip-audit, zizmor, pre-commit, gitleaks, actionlint. See docs/TOOLING.md.

- Phase A finished: run metadata, replay bundle, record flags and matrix, the record workflow, MCP servers, a pilot run and the full run `full-1` (3 models, 2 seeds, 3 shapes, 40 tasks, 720 episodes). Replay checks give 0 differences on Python 3.11 and 3.13 for every committed run.
- README leads with real-model results. Scripted tables stay under their own heading.

## Session 2 (2026-12-08)

- P03 and P04 done: paired comparisons and the failure taxonomy from real episodes.
- P06: shape D written from the taxonomy and recorded as run `full-2`. Done.
- P05: Petstore vendored, mock, 25 tasks, generated shapes A and C. Run `pet-2`. Done.
- S02 done: Outside check section generated from `results/outside_check.json`. Blocker B1 resolved.
- S04, S06 to S10 done, with the phase C review fixes logged in DECISIONS.md.
- Draft pull request #5 opened from `upgrade/v2` into `main`. It stays a draft until phase D.

## Session 3 (2026-12-10)

- S03 done: `results/engineering.json` holds both sides of the before and after table, `scripts/measure_engineering.py` writes it from real command output, and `toolcut readme` renders it into the README. The v0.1 side is the baseline of `main` at `8cc98c6`.
- S05 done: coverage floor in CI at 85 per cent (measured well above it), Hypothesis property tests in `tests/test_properties.py`, a mutmut score on `src/toolcut/shapes/` and `src/toolcut/sandbox.py`, `mypy --strict src/` clean, CodeQL, Scorecard and Dependabot workflows with every action pinned by SHA, and zizmor clean at medium.
- S11 done: the study kit is updated for v2, with new answers on the real-model runs, the outside check, the hardest bug and the Petstore run.
- P10 done: the Outside check carries the three public claims by link and number, and a stock MCP client lists every generated shape's tools without an error.
- S12 done: CHANGELOG for 0.2.0 with no tag, `docs/HUMAN_STEPS.md` rewritten for v2, and a Cowork prompt in `docs/handoff/COWORK_PROMPT.md`.
- Blocker B2: this sandbox has no GitHub credentials and no `gh`, so no `git push` ran and no commit reached the remote branch. The work is committed on the local branch and in `v2-phase-cd.patch`, and step 2.1 of docs/HUMAN_STEPS.md pushes it.

## Next

All phases are done. The owner publishes release `v0.2.0` from `main` after the pull request merges. The open items are in `docs/HUMAN_STEPS.md`.
