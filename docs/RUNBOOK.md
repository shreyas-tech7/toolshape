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
