# Baseline: toolcut v0.1.0-rc1

The "before" side of the before and after table. Measured on 2026-12-07 on the first v2 session, from real commands, on the `main` commit `8cc98c6`.

| Measure | Value | Command |
| --- | --- | --- |
| Tests | 267 collected: 264 passed, 3 failed, 1 skipped on this machine (Python 3.13). The 3 failures were an environment check, a rule on the frozen v2 brief and a missing walkthrough line, fixed in the first v2 commit. After the fix, 266 passed and 1 skipped. | `./init.sh`, `pytest -q` |
| Line coverage on `src/toolcut` | 88% (2,317 statements, 269 missed). The MCP server and oracle helper child processes are only partly measured. | `pytest --cov=src/toolcut` |
| `ruff check src tests scripts` | clean | `.venv/bin/python -m ruff check src tests scripts` |
| Type check | none configured | not run |
| Mutation score | none | not run |
| CI on `main` | passing: last 3 runs of the `CI` workflow all succeeded, newest on commit `08ce270` | `gh api repos/<owner>/<repo>/actions/runs` |
| Package version | `0.1.0rc1`, no release workflow | `pyproject.toml` |

## README headline numbers

| Number | Value | Lane |
| --- | --- | --- |
| Oracle passes | 40 of 40 in every shape | scripted oracle, no model |
| Wrong agents pass | 0 of 240 | scripted |
| Tool list bytes | A 8,265, B 4,739, C 1,136 | measured over MCP, no model |
| Calls per task (oracle) | A 7.1, B 6.2, C 2.0 | scripted oracle |
| Input tokens per task | A 54,467, B 38,707, C 3,765 | `fake-oracle-replay`, a local fake endpoint that replays the oracle |
| Real-model results | none | no model had run |

Every headline number comes from a fake or scripted source. That is the problem v0.2.0 fixes.

## The v0.2.0 side

The after column of the before and after table is measured on branch `upgrade/v2` and written to `results/engineering.json` by `scripts/measure_engineering.py`. It covers the same five measures as the table above: the test suite, line coverage on `src/toolcut`, the ruff result, `mypy --strict src/` and the mutmut score on the shape generator and the sandbox policy. The README renders that file with `toolcut readme`, so the numbers on the page are never typed by hand.

The headline numbers move from a fake endpoint to real open models in GitHub Actions. `results/record/full-1/`, `full-2/` and `pet-2/` hold those runs, and the README headline is built from them with `toolcut readme`.
