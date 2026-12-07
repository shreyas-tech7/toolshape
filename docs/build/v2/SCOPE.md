# Scope: toolcut v0.2.0

## Problem
Teams that put an API behind MCP guess how to shape the tools. A bad shape costs tokens, calls and task success. toolcut turns the guess into a measured rule.

## User
An engineer who is about to ship an MCP server and wants to know which tool shape to pick before they do.

## Flow: input, model step, output
- Input: a fixed API (TaskDesk, then one public OpenAPI spec), a task list with gold end states written by code, and three or four tool shapes served over MCP stdio.
- Model step: a small open model run by Ollama on a GitHub Actions runner, driven by the agent loop. Temperature 0 and a fixed seed.
- Output: per shape and model, success with intervals, tool calls, provider tokens and wall time. Paired shape comparisons. A failure taxonomy. A `toolcut audit` report for any spec.

## Version 2 goals
1. Real numbers from at least two model families, recorded in Actions, replayable offline.
2. An outside check against public claims for code execution with MCP, plus a stock MCP client that lists the generated tools.
3. A second API from a real public OpenAPI spec, and a fourth shape suggested by the failures.
4. `toolcut audit`, a design rules page and a side-by-side transcript viewer.
5. A package that installs from a wheel, a release workflow, coverage, type checks, property tests, a mutation score and supply-chain checks.

## Non-goals
- Ranking models. Small open models on a CPU are not frontier models and results do not carry over.
- A security sandbox. The `run_code` sandbox guards the local benchmark only.
- Paid models, paid services or keys that are required.
- New ideas beyond this list. They go in `docs/PROPOSALS.md`.

## Data permission
Synthetic data and public OpenAPI specs only. Each dataset gets its license and revision in `docs/DATA.md` before use. No personal data.

## Human approval points
The owner merges the pull request, publishes the GitHub release, turns on PyPI publishing, renames the repo and spot-checks 20 labeled cases. The agent never merges, tags or publishes.

## Failure handling
- A record run that fails twice: log a blocker and use the fallback in the brief.
- A model with no reliable tool calling: use a JSON action format for all shapes and say so.
- A step that needs a key or a sign-in: skip it and list it in `docs/HUMAN_STEPS.md`.

## Success measure and pass mark
Every Done-means item (S01 to S12, P01 to P10) is true, or blocked with a fallback and a manual step. README numbers match results files and a test enforces it. Pass mark: `./init.sh` green, coverage at 85% or more on `src/`, `mypy --strict src/` clean, the release check passes.

## Deploy path
GitHub Pages from Actions for the docs site. `release.yml` builds the wheel on a published release and publishes to PyPI only when the repo variable `PUBLISH_PYPI` is `true`.

## Costs
Zero. Public-repo Actions minutes, open models, free tools.

## Assumptions
- Public-repo Actions runners keep 4 CPUs, 16 GB and open internet.
- Ollama serves an OpenAI-compatible `/v1/chat/completions` with tool calls and honors `seed`.
- Context length is set with the `OLLAMA_CONTEXT_LENGTH` variable because `/v1` has no `num_ctx` option.
- The two model families are Qwen (`qwen2.5:3b`) and Llama (`llama3.2:3b`), both listed with tool support.
