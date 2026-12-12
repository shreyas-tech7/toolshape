# Quickstart

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/). Nothing below needs a key or the network after install.

```bash
git clone https://github.com/shreyas-tech7/toolshape.git
cd toolshape
./init.sh                                   # install, lint, run every test offline
.venv/bin/toolcut demo --task t07           # one task solved in each shape over MCP
.venv/bin/toolcut oracle --transport mcp    # the oracle and the wrong agents on every task and shape
.venv/bin/toolcut replay --run-dir results/record/full-2/qwen2.5-7b-s1 --out out/r --tasks t09 --show
.venv/bin/toolcut readme --check            # fails if the README differs from the results files
```

The `replay` line replays one task of a real recorded run from its committed fixtures. It never calls a model, and it fails if the agent loop would send a different request than the one recorded.

## Check your own API

Point `toolcut audit` at an OpenAPI 3 JSON file. It prints the tool list size of the generated shapes A and C, the spec features that drew failures in the real runs here, and a suggested shape.

```bash
.venv/bin/toolcut audit src/toolcut/petstore/openapi.json
```

## Record your own run

To record with a hosted model, put a free key in an environment variable and point `toolcut record` at any OpenAI compatible endpoint. The run is resumable. To record with open models in GitHub Actions instead, follow the [Runbook](RUNBOOK.md#rerun-the-record-lane).

```bash
export GROQ_API_KEY=...      # never commit it
.venv/bin/toolcut record --run-dir runs/model --base-url https://api.groq.com/openai/v1 \
  --model llama-3.1-8b-instant --key-env GROQ_API_KEY
```

To try your own tool design, follow [Adding a shape](ADDING_A_SHAPE.md).
