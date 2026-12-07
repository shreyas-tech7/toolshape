Session: running since 2026-12-07T14:18:38Z

# Progress (v2)

| Phase | Name | State | Date |
| --- | --- | --- | --- |
| A | Real numbers | done | 2026-12-07 |
| B | Depth and outside check | not started | |
| C | Ship | not started | |
| D | Prove and polish | not started | |

## Session 1 (2026-12-07)

- Branch `upgrade/v2` from `main` at `8cc98c6`.
- First-run files written: BASELINE.md, SCOPE.md, feature_list.json, DECISIONS.md, BLOCKERS.md, PLAN.md.
- Baseline fixes: social preview check, prose test skip for the frozen brief, walkthrough line.
- Tools installed: graphify, pip-audit, zizmor, pre-commit, gitleaks, actionlint. See docs/TOOLING.md.

- Phase A finished: run metadata, replay bundle, record flags and matrix, the record workflow, MCP servers, a pilot run and the full run `full-1` (3 models, 2 seeds, 3 shapes, 40 tasks, 720 episodes). Replay checks give 0 differences on Python 3.11 and 3.13 for every committed run.
- README leads with real-model results. Scripted tables stay under their own heading.
- Draft pull request opened from `upgrade/v2` into `main`. It stays a draft until phase D.

## Next

Next session starts at phase B: P03 paired bootstrap from real episodes, P04 failure taxonomy, P05 second API (download the Petstore spec from petstore3.swagger.io/api/v3/openapi.json, version 1.0.27, Apache 2.0, and vendor it under `data/petstore` with a `docs/DATA.md` entry), P06 fourth shape from the taxonomy, S02 outside check. Blocker B1 (outside pages could not be read) is in BLOCKERS.md.
