Session: running since 2026-12-12T19:23Z (session 4)

# Progress (v2)

| Phase | Name | State | Date |
| --- | --- | --- | --- |
| A | Real numbers | done | 2026-12-07 |
| B | Depth and outside check | done | 2026-12-08 |
| C | Ship | in progress | 2026-12-12 |
| D | Prove and polish | in progress | 2026-12-12 |

## Session 4 (2026-12-12)

- This session has GitHub API access but no git push credentials, so commits reach `upgrade/v2` through the GitHub app.
- Found on resume: S03, S05, S11, P10 and S12 do not pass on the branch. The phase C and D work named in PR #5 never reached the branch (`v2-phase-cd.patch` is not in the repo either), so this session redoes it.
- Working: the before and after renderer, the mypy strict pass, the study kit, the stock-client line in the Outside check and the v2 hand-off.
