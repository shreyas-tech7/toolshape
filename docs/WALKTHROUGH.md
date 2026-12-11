# Walkthrough

A tour of every file, in the order a request flows through the code. Read it with the code open.

## 1. The fixed API

TaskDesk is a small invented project tracker. Holding it fixed is what lets the benchmark compare tool designs and nothing else.

- `src/toolcut/taskdesk/ops.py` lists every endpoint once: its name, method, path, parameters and whether it writes. Everything else is built from this list, so the shapes cannot drift apart.
- `src/toolcut/taskdesk/db.py` holds the seeded data and the rules, like "an assignee must be an active member of the project". The clock is fixed and the seed is fixed, so every run starts from the same state.
- `src/toolcut/taskdesk/server.py` serves the endpoints over HTTP on 127.0.0.1 with the standard library only. Two admin routes, guarded by a token, dump and reset the data for the scorer.
- `src/toolcut/taskdesk/client.py` is the typed Python client. Shapes B and C call it, and so does the run_code sandbox.
- `src/toolcut/taskdesk/__init__.py` exports those pieces.

## 2. The three shapes

- `src/toolcut/shapes/base.py` defines a shape as a tool list plus a dispatch method. It turns every error into tool output with an error flag, so an agent never sees a crash.
- `src/toolcut/shapes/shape_a.py` makes one tool per endpoint straight from `ops.py`.
- `src/toolcut/shapes/shape_b.py` has task-sized tools. They accept names as well as ids, read every page for you and update many tasks in one call.
- `src/toolcut/shapes/shape_c.py` has `search_api`, which ranks client methods by word overlap, and `run_code`, which hands a script to the sandbox.
- `src/toolcut/shapes/example_grouped.py` is the example shape E from the shape guide. It is not part of the benchmark.
- `src/toolcut/shapes/__init__.py` holds the `SHAPES` registry.
- `src/toolcut/sandbox.py` runs a script in a child process with CPU and memory limits, a wall clock timeout, an audit hook that blocks network, files and processes, and an AST check that rejects dunders and dangerous names.

## 3. MCP and sessions

- `src/toolcut/mcp_server.py` serves one shape over MCP stdio with the low level server from the MCP SDK. It refuses any API address that is not local.
- `src/toolcut/sessions.py` gives the harness one interface for both transports: in process for fast tests and a real MCP client for the measured runs. Every session logs each call's bytes and time.

## 4. Tasks and scoring

- `src/toolcut/tasks.py` has the forty tasks. Each one has a prompt, a check on the end state and the tables it may touch.
- `src/toolcut/scorer.py` runs the task's check and then a collateral check: rows the task should not touch must equal the seed.

## 5. Agents without a model

- `src/toolcut/oracle_helpers.py` is a small helper layer used by every plan.
- `src/toolcut/solutions.py` has one plan per task, written against those helpers.
- `src/toolcut/oracle.py` runs a plan through each shape: through per-endpoint tools for A, through task-sized tools for B and as one script for C. It also defines the noop and swap wrong agents.
- `src/toolcut/harness.py` runs one episode: reset the API, run the agent, dump the end state and score it.

## 6. The agent loop

- `src/toolcut/agent.py` is a tool-calling loop for any OpenAI-compatible endpoint. It sends tool results back as data, records exchanges to fixtures, replays them and counts tokens from the provider or by estimate.
- `src/toolcut/fake_provider.py` is a local endpoint that replays the oracle's calls one per turn. It is how the loop runs with no model.
- `src/toolcut/runner.py` is the resumable record run, a state machine over task, shape and repeat with pending, done and failed states. It stores the seed, temperature, context length and model digest of each run.
- `results/record/<run_id>/` holds one real-model run: `status.json` says which jobs finished, and each model and seed has a `state.json` and a `fixtures.json.gz` that replays offline.
- `src/toolcut/bundle.py` packs a run's fixtures into one gzipped file and unpacks them for replay.
- `src/toolcut/shapes/shape_d.py` is shape D, built from the failure taxonomy of the first real run: one job per tool, ids as strings and lists as JSON text accepted, `new_name` for renames, and errors that list the valid arguments or the tool that lists real ids. `tests/test_shape_d.py` ties each change to the failure it answers.
- `src/toolcut/openapi.py` reads any OpenAPI 3 spec into a flat list of operations (path, query and JSON body arguments) and calls them over HTTP. `src/toolcut/shapes/spec_shapes.py` builds shapes A and C for a second API from that list, so no tool is written by hand. `src/toolcut/apis.py` is the one switch between TaskDesk and Petstore: shapes, server, tasks and system prompt.
- `src/toolcut/petstore/` is the second API. `openapi.json` is the vendored Swagger Petstore spec (Apache 2.0, see `docs/DATA.md`). `db.py` is the in memory store, seeded from the spec's examples plus rows in the same form. `server.py` serves it over HTTP with the same admin dump route as TaskDesk. `tasks.py` holds the Petstore tasks and their checks, written in code from the seed. `solutions.py` holds the oracle plans. `tests/test_second_api.py` checks the spec hash, the generated tools, the oracle and the wrong agents.
- `src/toolcut/audit.py` is `toolcut audit`: it reads any OpenAPI 3 spec and prints the tool list size of the generated shapes A and C, risks tied to the taxonomy tags (ids that cannot be listed, integer ids, nested bodies, long optional lists, missing summaries, a tool list over budget) and a suggested shape from the real pass rates. `src/toolcut/taskdesk/spec.py` writes TaskDesk as an OpenAPI 3 document for it (`toolcut export-openapi`). `tests/test_audit.py` runs it on both APIs.
- `docs/rules.md` is the tool design rules page. Its rules section is written by `toolcut readme` from the results files (`report.rules_page`), and `tests/test_rules.py` checks that every rule carries numbers.
- `docs/results.md` holds the detail results: the failure taxonomy and the scripted runs (oracle, paired differences against shape A, wins by category). Its tables are written by `toolcut readme`, so the README keeps the main real model results.
- `docs/index.md` is the home page of the docs site, `docs/quickstart.md` its quickstart and `docs/DESIGN.md` the design doc: context, goals, non goals, design, alternatives weighed, trade offs and risks.
- `docs/cli.md` is the CLI reference. `scripts/make_cli_reference.py` writes it from the argument parser's actions, so the page is the same on every Python version, and `--check` fails if it is stale.
- `site/mkdocs.yml` and `site/requirements.txt` build the docs site with pinned mkdocs-material. `.github/workflows/pages.yml` builds it on `main` or by hand and deploys it from Actions. `tests/test_site.py` checks that every docs page is in the nav or left out on purpose.
- `docs/demo.svg` is the terminal recording near the top of the README. `scripts/make_demo_svg.py` writes it by replaying one task of the committed qwen2.5:7b record runs offline, and `tests/test_demo_svg.py` checks it is current.
- `docs/writeup.md` is the plain language write up of the study. Every number in it links to the results file it came from, and `tests/test_writeup.py` checks each one against that file or the generated tables.
- `docs/viewer/index.html` is the transcript viewer: pick a model and a task and see every shape side by side. `docs/viewer/data.json` holds seed 1 of the merged runs, replayed offline by `scripts/make_viewer.py` (`--check` fails if it is stale). The page puts model text in the DOM with `textContent` only. `tests/test_viewer.py` checks the data against the state files and the page for HTML injection.
- `.github/workflows/release.yml` builds the package on a published release, attaches it, and publishes to PyPI with trusted publishing only when the repo variable `PUBLISH_PYPI` is `true`. It uses no third-party action. The `wheel` job in `ci.yml` installs the built wheel in a fresh venv and runs the CLI.
- `docs/PROPOSALS.md` lists ideas left out of the v2 scope. Some of them are open as GitHub issues.
- `docs/DATA.md` lists every dataset and outside file with its source, license and revision.
- `results/outside_check.json` holds the outside numbers (link, date, before and after) that the README's Outside check compares with shape C. `tests/test_outside_check.py` checks that every number in that section comes from it or from a results file.
- `src/toolcut/taxonomy.py` replays every failed real episode offline and tags why it failed. It writes `results/taxonomy.json` (tags) and `results/taxonomy.json.gz` (tags with full transcripts). `tests/test_taxonomy.py` checks each rule and that the committed file covers every failed episode.
- `src/toolcut/record_request.py` reads `record/request.json` and prints the job matrix of the record workflow. It refuses bad input.
- `src/toolcut/record_collect.py` merges the shard folders of a record run, packs the fixtures and writes `status.json`.

## 7. Numbers

- `src/toolcut/metrics.py` has the Wilson interval, the bootstrap and the paired bootstrap.
- `src/toolcut/report.py` turns the results files into tables for the README, the report and the site.
- `src/toolcut/cli.py` is the `toolcut` command. Every results file comes from one of its subcommands.
- `src/toolcut/__init__.py` holds the version.
- `results/tool_sizes.json`, `results/oracle.json` and `runs/scripted/state.json` are the committed results. `runs/scripted/fixtures/` holds one fixture per scripted episode.
- `results/security/` holds the raw scanner output: `mcp-scanner-shape_A.txt`, `mcp-scanner-shape_B.txt` and `mcp-scanner-shape_C.txt`.

## 8. Tests

- `tests/conftest.py` blocks every network connection that is not local and starts a fresh API for each test.
- `tests/test_network_guard.py` proves the guard works.
- `tests/test_fakeapi.py` covers the API's routes and rules.
- `tests/test_tasks.py` checks that each task's check fails on the seed and that tasks are well formed.
- `tests/test_shapes.py` covers each shape's tools and errors.
- `tests/test_capability_matrix.py` runs every operation through every shape and checks the effect is the same.
- `tests/test_sandbox.py` covers network, files, time, memory and processes.
- `tests/test_mcp_servers.py` starts the real MCP servers.
- `tests/test_oracle.py` runs the oracle and the wrong agents on all tasks.
- `tests/test_agent_loop.py` covers the loop, both token paths, fixtures, retries and tool output as data.
- `tests/test_record_run.py` stops and resumes a record run.
- `tests/test_record_meta.py` checks the seed, token cap, digest and run settings. `tests/test_record_cache.py` checks the replay bundle. `tests/test_record_matrix.py` checks the request file and the matrix. `tests/test_record_collect.py` checks the merge of shards. `tests/test_record_results.py` checks the real-model tables. `tests/test_paired_real.py` checks the paired shape comparisons from real episodes.
- `tests/test_metrics.py`, `tests/test_report.py`, `tests/test_readme_sync.py` and `tests/test_cli.py` check the numbers and the pages.
- `tests/test_shape_guide.py` runs the shape guide's example.
- `tests/test_repo_quality.py` checks the files, the writing rules, the study kit and the hand-off.
- `tests/test_standard_files.py` checks the standard files from the December 2026 cleanup and runs the sandbox eval cases.

## 9. Scripts and pages

- `scripts/make_site.py` writes `docs/index.html`. `scripts/make_social_preview.py` draws `docs/social-preview.png`. Both have a `--check` mode used by CI.
- `scripts/make_demo.sh` writes `docs/DEMO.md` from a real terminal session.
- `scripts/make_cli_reference.py` writes `docs/cli.md` from the toolcut argument parser.
- `scripts/make_demo_svg.py` writes `docs/demo.svg`, an animated recording of a real replay run, with no outside tool. `--check` fails if it is stale.
- `scripts/make_demo_gif.py` writes `docs/demo.gif`, the quickstart recording in the README, by running three commands and drawing their output. It needs Pillow, which `uv run --no-project --with pillow` provides.
- `scripts/check_links.py` checks every relative link offline.
- `scripts/prove_sandbox_tests.py` breaks the sandbox on purpose and checks that its tests then fail.
- `README.md` is the front page. `docs/REPORT.md` is the full report.

## 10. Project files

- `init.sh` installs, lints and tests. `pyproject.toml` declares the package. `.github/workflows/ci.yml` runs the same steps on GitHub. `.github/workflows/record.yml` runs real open models with Ollama when `record/request.json` changes. That file holds the models, seeds, tasks and shapes of the run. The issue templates live under `.github/ISSUE_TEMPLATE/`.
- `.env.example` names the key variables. `.gitignore` keeps keys and build output out. `.pre-commit-config.yaml` runs gitleaks. `.gitattributes` keeps line endings as LF and marks images as binary.
- `AGENTS.md` holds the shared agent rules and the project commands. `docs/RUNBOOK.md` says how to run, roll back and fix common errors. `docs/SCOPE.md` says what the agent may and must never do. `evals/cases.jsonl` lists run_code scripts with the verdict the sandbox must give.
- `LICENSE` is MIT. `CHANGELOG.md`, `CONTRIBUTING.md`, `docs/GITHUB_ABOUT.md` and `docs/topics.txt` are for the GitHub page.
- `CLAUDE.md` points a new session at the build files. The v1 files `PROJECT_CONTEXT.md`, `PROGRESS.md`, `feature_list.json`, `HANDOVER.md`, `DECISIONS.md` and `BLOCKERS.md` are in `docs/build/v1/`. The v2 ones are in `docs/build/v2/`. `SECURITY.md` says how to report a problem and `CITATION.cff` how to cite the repo.
- `docs/PLAN.md` and `docs/ENVIRONMENT.md` record the plan and the machine. `docs/build/BUILD_PROMPT.md` is the prompt the build followed. `docs/build/v2/UPGRADE_PROMPT.md` is the brief for the v0.2.0 upgrade. `docs/build/v2/SCOPE.md`, `PLAN.md`, `BASELINE.md`, `DECISIONS.md`, `BLOCKERS.md`, `PROGRESS.md` and `feature_list.json` in that folder are its working files. `docs/TOOLING.md` lists the tools the upgrade uses.
- `docs/ADDING_A_SHAPE.md` is the shape guide. `docs/SECURITY_CHECKS.md` covers the scanner and the sandbox.
- `docs/INTERVIEW_QA.md` and this WALKTHROUGH.md are the study kit. `docs/RELEASE_CHECK.md` and `docs/HUMAN_STEPS.md` are the hand-off.
