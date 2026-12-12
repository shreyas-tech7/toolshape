# Runbook

toolcut is a command-line benchmark. It starts local MCP servers and a fake API only while a command runs. There is no hosted service and no database.

## Start

```bash
./init.sh
source .venv/bin/activate
toolcut oracle --transport mcp --out out/oracle.json
toolcut replay --out out/replay
toolcut readme --check
```

## Stop

Every command ends by itself and stops the servers it started. Press Ctrl+C to stop one early. A record run is resumable: run the same command again and it picks up where it stopped.

## Deploy

There is nothing to deploy. People install it from the repo with `./init.sh` or `pip install -e .`.

## Roll back

- A merged change on `main`: revert the merge commit with `git revert -m 1 <merge sha>` and open a PR.
- A bad record run: delete its output folder under `out/` on your machine and run again.

## Check health

- `./init.sh` must end with `init.sh: all checks passed`.
- `.venv/bin/toolcut oracle --transport mcp` must solve every task, and the wrong agents must fail.
- `.venv/bin/toolcut readme --check` and `.venv/bin/python scripts/make_site.py --check` must pass.

## Rotate a key (owner steps)

Only record mode uses a key. You name its variable with `--key-env`, for example `GROQ_API_KEY`.

1. Create a new key in the provider console (free tier).
2. Put it in your shell or a git ignored `.env`. Never commit it.
3. Delete the old key in the provider console.
4. Run a record run with `--limit 1` to confirm the endpoint answers.

## Common errors

| Error | What it means | Fix |
| --- | --- | --- |
| `refusing to send a key over plain http ...` | The base URL is http and not local. | Use the https URL of the provider. |
| `HTTP 4xx from ...` | The provider refused the request. | Check the key, the model name and the free-tier limits. |
| `cannot reach ...` | No network path to the provider. | Check your connection or proxy, and `SSL_CERT_FILE`. |
| `request ... differs from the recorded one` | Replay found a changed request. | The prompt or tools changed. Record again or revert the change. |
| `ScriptRejected: ...` | A run_code script broke a sandbox rule. | Expected for unsafe code. The agent sees the error and can retry. |
| `--check` steps fail in CI | Generated files do not match the result files. | Run the command without `--check` and commit the result. |

## Rerun the record lane

Real model runs happen only in GitHub Actions, in `.github/workflows/record.yml`. Nothing runs on your machine and no key is needed, because the models are open models served by Ollama on the runner.

1. On a branch that is not `main`, edit `record/request.json`. Give it a new `run_id` (a run id that already has results is refused), the models, seeds, shapes and `api` (`taskdesk` or `petstore`).
2. Push the branch. The push starts the workflow. You can also start it by hand from the Actions tab.
3. The plan job splits the run into one shard per model, seed and shape. Each shard records its episodes and their fixtures. The collect job merges the shards into `results/record/<run_id>/`, rebuilds the generated files and commits them to the branch.
4. Pull the branch, run `./init.sh`, and check `toolcut readme --check` and `scripts/make_viewer.py --check`.

A newer run replaces an older one cell by cell (model, seed and shape) when it holds more tasks, so a partial rerun can fill gaps without hiding a complete run.

## Recover from a failed record run

| Symptom | Cause | Fix |
| --- | --- | --- |
| The plan job says the run id exists | `results/record/<run_id>/` is already committed | Pick a new `run_id`. |
| A shard times out or fails | The model is slow on the 4 CPU runner | The collect job still runs and keeps the shards that finished. Lower `max_turns`, or record the missing shapes under a new run id. |
| The collect job cannot push | Someone pushed to the branch while it ran | Rerun the failed collect job from the Actions tab. It downloads the shard artifacts again. |
| Items marked failed in `state.json` | The model server dropped a request | Start a new run id with only those shapes. The merge ranks a cell by how many tasks it holds and counts failed items too ([issue 7](https://github.com/shreyas-tech7/toolshape/issues/7)), so check the merged table after the run. |
| `replay` reports outcome differences | Code that builds the request changed after the recording | Revert the change or record again. A replay never calls a model. |
| The viewer check fails after a run | `docs/viewer/data.json` was built before the new run | Run `.venv/bin/python scripts/make_viewer.py` and commit. |
