# toolcut v0.2.0 Implementation Plan

> **For agentic workers:** use superpowers:executing-plans, inline, one feature at a time. Steps use checkbox syntax. The feature ids match `docs/build/v2/feature_list.json`.

**Goal:** Take toolcut from a scripted-only v0.1.0-rc1 to a v0.2.0 whose headline numbers come from real open models run over real MCP.

**Architecture:** The agent loop, the MCP servers, record mode and replay already exist. Phase A adds run metadata, a gzipped replay bundle, a job matrix script and a GitHub Actions workflow that runs Ollama on a runner. A final job merges the results and commits them. Reports and the README read only the committed files.

**Tech Stack:** Python 3.11+, `mcp==2.3.0`, standard library, pytest, ruff. Ollama (pinned container) in Actions only.

**Spec:** `docs/build/v2/UPGRADE_PROMPT.md` (Part 1 and Part 2) and `docs/build/v2/SCOPE.md`.

## Global Constraints

- Never type numbers into `README.md`. Edit the generators in `src/toolcut/report.py` and run `toolcut readme`.
- Tests run offline. The `conftest.py` guard blocks non-local sockets. Every subprocess has a timeout.
- Docs use no em dashes, no dashes as punctuation and no semicolons. `tests/test_repo_quality.py` checks it.
- New tracked files need a line in `docs/WALKTHROUGH.md`.
- Real-model numbers come only from `results/record/`. Scripted numbers keep their own table.
- Never change tasks, scorer checks or answer keys to make code pass.
- Work only on branch `upgrade/v2`. Never push to `main`, tag, merge or publish.
- Record settings: temperature 0, fixed seed, fixed context length. Pin every third-party action to a full SHA with the version in a comment. Top-level `permissions: contents: read`. Only `collect` gets `contents: write`.
- No secrets in files. Zero spend.

## Review Focus

- A fixture recorded before v2 must still replay. The `seed` key is added to the payload only when set, so the request hash of old fixtures does not change.
- A shard that fails or times out must not erase the others. `collect` must still merge what exists and write `status.json` with each job's result.
- A model that never returns tool calls (answers in prose) must count as a failed episode with a reason, not crash the run.
- Two runs with the same `run_id` must not mix. A new `run_id` writes a new folder under `results/record/`.
- The README must not claim a real-model number when `results/record/` has no complete run. The status line must say so.

## File map

- Modify `src/toolcut/agent.py`: `run_agent` takes `seed`.
- Modify `src/toolcut/runner.py`: `RunConfig` gets `seed`, `temperature`, `num_ctx`, `model_digest`, `lane`. These land in `state.json` meta.
- Create `src/toolcut/bundle.py`: `pack_fixtures`, `unpack_fixtures`.
- Modify `src/toolcut/cli.py`: `record` flags, `replay` reads bundles.
- Create `scripts/record_matrix.py`: request file to matrix JSON.
- Create `record/request.json`, `.github/workflows/record.yml`.
- Modify `src/toolcut/report.py`: real-model tables from `results/record/`.
- Tests: `tests/test_record_meta.py`, `test_record_cache.py`, `test_record_matrix.py`, `test_record_results.py`.

## Phase A

### Task 1 (R01): run metadata

**Files:** modify `src/toolcut/agent.py`, `src/toolcut/runner.py`, `src/toolcut/cli.py`. Test `tests/test_record_meta.py`.

**Interfaces:**
- Produces: `run_agent(task, session, chat, model, max_turns=20, temperature=0.0, seed: int | None = None) -> dict`. `RunConfig(..., seed: int | None = None, temperature: float = 0.0, num_ctx: int | None = None, model_digest: str = "", lane: str = "")`. `state.json` meta gains those keys.
- Produces: `ollama_digest(base_url: str, model: str, timeout: float = 10.0) -> str` in `agent.py`. It reads `GET <root>/api/tags` and returns the model's digest, or `""`.

- [ ] **Step 1:** Write `test_payload_has_seed_only_when_set` (a stub chat records payloads: `"seed" in payload` is false for `seed=None` and `payload["seed"] == 7` for `seed=7`), `test_meta_records_run_settings` (a scripted run with `seed=3, num_ctx=8192, model_digest="sha256:x"` writes those into `state.json` meta), `test_old_fixtures_still_replay` (`toolcut replay` on `runs/scripted` reports 0 differences), `test_ollama_digest_reads_tags` (a local `http.server` stub returns a tags list, the digest matches).
- [ ] **Step 2:** Run `pytest tests/test_record_meta.py`. Expect failures for the missing parameters.
- [ ] **Step 3:** Implement the signatures above. The state file check in `RunState.open` also refuses a changed `seed` or `temperature`.
- [ ] **Step 4:** Run the file, then `./init.sh`. Expect pass.
- [ ] **Step 5:** Commit `R01: run metadata`.

### Task 2 (R02): replay bundle

**Files:** create `src/toolcut/bundle.py`. Modify `cli.py` (`cmd_replay`). Test `tests/test_record_cache.py`.

**Interfaces:**
- Produces: `pack_fixtures(run_dir: Path) -> Path` writes `<run_dir>/fixtures.json.gz` (a JSON object, item key to fixture) and removes `<run_dir>/fixtures/`. `unpack_fixtures(run_dir: Path, dst: Path) -> None` writes `dst/fixtures/*.json` from the bundle or copies the folder.

- [ ] **Step 1:** Tests: round trip keeps every fixture byte for byte after `json.loads`. `toolcut replay --run-dir <packed run>` on a packed copy of `runs/scripted` gives 0 differences. A test over every folder under `results/record/` replays it and checks outcomes equal the recorded ones, and that the total size of `results/record/` is under 20 MB.
- [ ] **Step 2 to 4:** Fail, implement with `gzip` and `json`, pass.
- [ ] **Step 5:** Commit `R02: gzipped replay bundle`.

### Task 3 (R03): record flags and the job matrix

**Files:** modify `cli.py`. Create `scripts/record_matrix.py`, `record/request.json`. Test `tests/test_record_matrix.py`.

**Interfaces:**
- `toolcut record` gains `--seed INT`, `--temperature FLOAT`, `--num-ctx INT` (a label, because `/v1` cannot set it), `--lane TEXT`, and `--key-env` becomes optional. With `--base-url` on 127.0.0.1 it calls `ollama_digest` and stores the digest.
- `record/request.json`: `{"run_id": str, "models": [{"tag": str, "family": str}], "seeds": [int], "tasks": "all" | int | [str], "shapes": ["A","B","C"], "max_turns": int, "num_ctx": int, "temperature": 0}`.
- `scripts/record_matrix.py [--request PATH] -> prints {"include": [{"model","family","seed","shape","tasks","slug"}]}`. `tasks` is a space-separated id list. An int `N` picks `N` task ids stratified over the 5 categories in `TASKS` order.

- [ ] **Step 1:** Tests: the matrix has `len(models) * len(seeds) * len(shapes)` entries. `tasks: 6` gives 6 ids covering all 5 categories. Slug is `model-tag with : replaced by -`. A bad request (unknown shape, empty models) exits 2.
- [ ] **Step 2 to 4:** Fail, implement, pass.
- [ ] **Step 5:** Commit `R03: record flags and matrix script`.

### Task 4 (R04): record workflow

**Files:** create `.github/workflows/record.yml`. Create `scripts/record_collect.py` (merge, pack, `status.json`). Test: `actionlint`, `zizmor --min-severity medium`, `tests/test_record_matrix.py::test_collect_merges_shards`.

**Interfaces:**
- Triggers: `push` with `paths: [record/request.json]`, and `workflow_dispatch`. A job guard blocks forks.
- Jobs: `plan` (runs the matrix script), `shard` (matrix, `timeout-minutes: 300`, services via `docker run` of the pinned `ollama/ollama:0.40.21` image with `OLLAMA_CONTEXT_LENGTH`, cache for `~/.ollama`, pulls the model, runs `toolcut record`, uploads `out/<slug>-s<seed>-<shape>/`), `collect` (`if: always()`, `contents: write`, downloads artifacts, runs `scripts/record_collect.py`, `toolcut report`, `toolcut readme`, commits `record: <run_id>`).
- `scripts/record_collect.py --in DIR --out results/record/<run_id> --jobs-json FILE`: merges shard states per `<slug>-s<seed>`, packs fixtures, writes `status.json` with each job's result and the last 50 log lines of failed jobs.

- [ ] **Step 1:** Test the merge with two fake shard folders (one complete, one missing): output holds the merged state, a bundle, and `status.json` marks the missing shard as `missing`.
- [ ] **Step 2 to 4:** Fail, implement, pass. Run `actionlint` and `zizmor`. Fix findings.
- [ ] **Step 5:** Commit `R04: record workflow`.

### Task 5 (P01): MCP bytes match the README

**Files:** test `tests/test_mcp_servers.py`.

- [ ] Add `test_mcp_tool_bytes_match_readme_numbers`: list tools over MCP for A, B and C, compute definition bytes with the same function the sizes command uses, assert each equals `results/tool_sizes.json` and that the README text contains the formatted number. Expect pass at once, because the servers exist. Commit `P01: tool list bytes over MCP match the README`.

### Task 6 (P02, S01): real-model tables

**Files:** modify `src/toolcut/report.py`, `cli.py`, `scripts/make_social_preview.py`. Test `tests/test_record_results.py`.

**Interfaces:**
- `record_runs(root: Path) -> list[dict]` loads every `results/record/<run_id>/<slug>-s<seed>/state.json` of the newest complete run.
- `model_table(runs) -> str`: one row per (model, shape) pooled over seeds: passes with Wilson interval, mean tool calls, mean provider input and output tokens, mean wall seconds per task. Source line gives date, tag, digest, seed list and lane.
- `sections()["model"]` uses it. When no complete run exists, the old "no run" text stays. `status_line` says real models ran when they did.

- [ ] **Step 1:** Tests on a synthetic `results/record/` in a temp dir: the table has a row per model and shape, intervals present, and the "no run yet" text appears when the folder is empty. A hand-edited README number is caught by `readme --check`.
- [ ] **Step 2 to 4:** Fail, implement, pass.
- [ ] **Step 5:** Commit `P02: real-model results table`.

### Task 7: pilot run, then full run

- [ ] Commit `record/request.json` with run_id `pilot-1`, one model, one seed, `tasks: 6`. Push. Watch with `gh api repos/<owner>/<repo>/actions/runs?branch=upgrade/v2`. Read `status.json` from the `record: pilot-1` commit.
- [ ] Use the measured seconds per episode to size the full run. Commit a new request: two models, seeds 1 and 2, 40 tasks (or 24 stratified if the estimate is over 3 hours per job), three shapes.
- [ ] While it runs, do tasks from phase B that do not need results (second API spec research, taxonomy code).
- [ ] When the `record: <run_id>` commit arrives, merge it fast-forward, run `toolcut replay`, `toolcut report`, `toolcut readme`, `./init.sh`. Set `R03`, `R04`, `P02`, `S01` to true. Open the draft pull request.

## Phases B to D (outline)

- **B:** `S02` and `P10` need the Anthropic and Cloudflare figures read from their public posts. `P03` paired bootstrap from real episodes. `P04` taxonomy tagger over transcripts, rule based, tested on hand-labeled examples. `P05` second API from a public OpenAPI spec with a license that allows reuse, recorded in `docs/DATA.md`. `P06` shape D from what the taxonomy shows.
- **C:** `P07` audit command, `P08` rules page, `P09` viewer, then S03 to S10 (package, release workflow, coverage floor, hypothesis, mutmut on `shapes/` and `sandbox.py`, mypy, CodeQL, Scorecard, Dependabot, mkdocs site, write-up, demo, clean root, stack links).
- **D:** study kit, release check with fresh reviewers, hand-off files, pull request marked ready.
