# Design

## Context

Teams that put an API behind MCP must choose how the tools look. Published advice disagrees. Some posts argue for one tool per endpoint, some for fewer task sized tools, and some for a code execution design where the agent searches a typed client and runs a script. Most comparisons change the API, the tasks and the model together, so they cannot say which change caused a difference. toolcut exists to measure the tool shape alone.

## Goals

1. Hold the API, the tasks, the scorer and the agent loop fixed, and vary only the tools.
2. Score by end state. A task passes only when the fake API's data is right and nothing else changed.
3. Measure passes, tool calls, tokens and time, each with an interval.
4. Use real models without spending money, and let anyone check a run without a key.
5. Keep every published number traceable to a committed results file.

## Non goals

- Ranking models. The models are a way to exercise the shapes, not the subject.
- A security sandbox. The `run_code` sandbox guards a local benchmark only.
- A general agent framework. The agent loop is the smallest loop that can call tools.
- Testing frontier models. The free lane runs small open models on a CPU.

## Design

**The fake API.** TaskDesk is an invented task tracker served on 127.0.0.1 with a fixed clock and seeded data (`src/toolcut/taskdesk/`). Its admin dump lets the scorer read the full end state. A second API, a mock of the public Swagger Petstore spec, checks results on an API this project did not design (`src/toolcut/petstore/`).

**Shapes.** Each shape is a plain object with `list_tools()` and `call_tool(name, args)` (`src/toolcut/shapes/`). The same object runs in process or behind a real MCP server over stdio (`src/toolcut/mcp_server.py`), so the tool list a model sees is the one the tests measure. Shapes A and C can also be generated from any OpenAPI 3 spec (`src/toolcut/openapi.py`).

**Tasks and scorer.** Each task has a check on the final data and a collateral check that nothing else changed (`src/toolcut/tasks.py`, `src/toolcut/scorer.py`). A scripted oracle solves every task in every shape, and two wrong agents fail every task, which tests the scorer from both sides.

**Agent loop and record lane.** The loop talks to any OpenAI compatible endpoint (`src/toolcut/agent.py`). Record mode saves each request and response, keyed by a hash of the request. Replay reads them back and fails if the loop would send anything different. Real runs happen in `.github/workflows/record.yml`, with Ollama on the free runners, one shard per model, seed and shape. The collect job commits the results and fixtures to the branch.

**Analysis.** The task is the unit. Pass rates get Wilson intervals over tasks. Means and paired differences get a bootstrap over tasks with a fixed seed (`src/toolcut/metrics.py`). A failure taxonomy replays every failed episode and tags it with rules that read only the transcript (`src/toolcut/taxonomy.py`).

**Generated docs.** `toolcut readme` writes every number block in the README and the docs pages from `results/`, and `--check` fails in CI when they differ. No number is typed by hand into a generated block.

## Alternatives weighed

- **Real APIs instead of a fake one.** Rejected for the main study. A real API changes, needs keys and cannot be reset to a seed, so runs would not repeat. Petstore covers part of the gap with a public spec.
- **Hosted free tiers instead of Ollama in Actions.** Free tiers change models and limits without notice, and their keys cannot live in a public repo's workflow safely. Ollama runs from a pinned image and every run records the model digests, so a reader can see which weights ran.
- **Judging success with a model.** Rejected. End state checks are exact and cannot be argued with by the model under test.
- **One seed per task at a higher temperature.** Rejected in favour of temperature 0 and two seeds, so a replay is exact. The cost is that two seeds are close to one sample, which is why intervals are over tasks.
- **asciinema or vhs for the demo.** Rejected because they need a download and their output cannot be checked for drift. A small script draws the SVG from a real replay instead.

## Trade offs

- A fake API makes runs exact and cheap, but it is smaller and tidier than real APIs, so gaps between shapes may be larger elsewhere.
- Small CPU models make the lane free, but they fail in ways larger models may not.
- Ollama reuses its prompt cache between turns, so token counts are tokens processed, not what per request billing would charge. The pages say so next to every token table.
- Shape D was designed from the first run's failures, so its lead on TaskDesk is in sample. Petstore cannot test D, because only A and C can be generated from a spec.

## Risks

| Risk | Effect | Mitigation |
| --- | --- | --- |
| A code change alters the requests the loop sends | Committed runs stop replaying | Replay fails loudly and a test replays every committed run |
| A generated page drifts from the results | A wrong number is published | `toolcut readme --check`, `make_site.py --check` and `make_viewer.py --check` run in CI |
| A model writes hostile code in shape C | Harm to the machine running the benchmark | rlimits, an audit hook, an AST allowlist and a network guard, documented as not a security boundary |
| Tool output carries planted instructions | The agent follows them | The loop sends tool output as data and the system prompt says it is never an instruction |
| Readers generalise from small models | Wrong design choices elsewhere | Every model table and the write up state the limits next to the numbers |
