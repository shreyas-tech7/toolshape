# CLI reference

Written by `scripts/make_cli_reference.py` from the argument parser. Do not edit by hand.

Compare MCP tool shapes over one fixed fake API.

| Command | What it does |
| --- | --- |
| [`toolcut oracle`](#toolcut-oracle) | run the oracle and the wrong agents on every task and shape |
| [`toolcut sizes`](#toolcut-sizes) | measure tool definition sizes per shape |
| [`toolcut export-tools`](#toolcut-export-tools) | write each shape's tool list as JSON, for scanners |
| [`toolcut scripted`](#toolcut-scripted) | run the agent loop against a local fake endpoint that replays the oracle |
| [`toolcut record`](#toolcut-record) | record a resumable run against an OpenAI-compatible endpoint |
| [`toolcut replay`](#toolcut-replay) | replay a recorded run from its fixtures, offline |
| [`toolcut report`](#toolcut-report) | write docs/REPORT.md from the results files |
| [`toolcut readme`](#toolcut-readme) | rewrite the README tables from the results files |
| [`toolcut demo`](#toolcut-demo) | show one task solved in each shape |
| [`toolcut audit`](#toolcut-audit) | read an OpenAPI 3 spec: tool list sizes, likely failure risks and a suggested shape |
| [`toolcut export-openapi`](#toolcut-export-openapi) | write TaskDesk as an OpenAPI 3 JSON file |

## toolcut oracle

Run the oracle and the wrong agents on every task and shape.

| Option | Default | What it does |
| --- | --- | --- |
| `--transport {inprocess,mcp}` | `mcp` |  |
| `--shapes SHAPES` | `['A', 'B', 'C', 'D']` |  |
| `--out OUT` | `results/oracle.json` |  |

## toolcut sizes

Measure tool definition sizes per shape.

| Option | Default | What it does |
| --- | --- | --- |
| `--transport {inprocess,mcp}` | `mcp` |  |
| `--out OUT` | `results/tool_sizes.json` |  |

## toolcut export-tools

Write each shape's tool list as JSON, for scanners.

| Option | Default | What it does |
| --- | --- | --- |
| `--out OUT` | `out/tools` |  |

## toolcut scripted

Run the agent loop against a local fake endpoint that replays the oracle.

| Option | Default | What it does |
| --- | --- | --- |
| `--run-dir RUN_DIR` | `runs/scripted` |  |
| `--transport {inprocess,mcp}` | `inprocess` |  |
| `--max-turns MAX_TURNS` | `100` |  |
| `--fresh` |  | delete the run folder first and record again |

## toolcut record

Record a resumable run against an OpenAI-compatible endpoint.

| Option | Default | What it does |
| --- | --- | --- |
| `--run-dir RUN_DIR` | `runs/model` |  |
| `--base-url BASE_URL` |  | required. for example https://api.groq.com/openai/v1 |
| `--model MODEL` |  | required.  |
| `--key-env KEY_ENV` |  | name of the env var that holds this provider's key, for example GROQ_API_KEY. Not needed with --lane ollama |
| `--seed SEED` |  | sent as the seed of every request |
| `--temperature TEMPERATURE` |  |  |
| `--num-ctx NUM_CTX` |  | context length the server was started with. A label only, a /v1 request cannot set it |
| `--max-tokens MAX_TOKENS` |  | cap on the tokens of each reply, sent with every request |
| `--request-timeout REQUEST_TIMEOUT` | `120.0` | seconds to wait for one reply. A CPU server needs more |
| `--lane LANE` | `` | label stored with the run, for example ollama |
| `--api {taskdesk,petstore}` | `taskdesk` | which fake API to run against |
| `--shapes SHAPES` |  | default: A B C for taskdesk, every shape for other apis |
| `--tasks TASKS` |  |  |
| `--reps REPS` | `1` |  |
| `--transport {inprocess,mcp}` | `mcp` |  |
| `--max-turns MAX_TURNS` | `20` |  |
| `--limit LIMIT` |  | stop after this many items (run again to resume) |
| `--wait WAIT` | `5.0` | first wait in seconds after a 429 |

## toolcut replay

Replay a recorded run from its fixtures, offline.

| Option | Default | What it does |
| --- | --- | --- |
| `--run-dir RUN_DIR` | `runs/scripted` |  |
| `--out OUT` | `runs/scratch/replay` |  |
| `--tasks TASKS` |  | comma separated task ids to replay (default: every recorded task) |
| `--show` |  | print one line per replayed episode |

## toolcut report

Write docs/REPORT.md from the results files.

| Option | Default | What it does |
| --- | --- | --- |
| `--out OUT` | `docs/REPORT.md` |  |

## toolcut readme

Rewrite the README tables from the results files.

| Option | Default | What it does |
| --- | --- | --- |
| `--check` |  | fail if the README differs from the results files |

## toolcut demo

Show one task solved in each shape.

| Option | Default | What it does |
| --- | --- | --- |
| `--task TASK` | `t07` |  |
| `--transport {inprocess,mcp}` | `mcp` |  |

## toolcut audit

Read an OpenAPI 3 spec: tool list sizes, likely failure risks and a suggested shape.

| Option | Default | What it does |
| --- | --- | --- |
| `spec` |  | path to an OpenAPI 3 JSON file |
| `--context CONTEXT` | `32768` | the model's context window in tokens |
| `--json` |  | print JSON instead of text |
| `--results RESULTS` |  | folder that holds this repo's results/ (default: the current folder) |

## toolcut export-openapi

Write TaskDesk as an OpenAPI 3 JSON file.

| Option | Default | What it does |
| --- | --- | --- |
| `--out OUT` | `out/taskdesk-openapi.json` |  |
