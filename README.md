# toolcut

[![CI](https://github.com/shreyas-tech7/toolshape/actions/workflows/ci.yml/badge.svg)](https://github.com/shreyas-tech7/toolshape/actions/workflows/ci.yml)

<!-- toolcut:status:start -->
**Status:** v0.2.0, tool shapes compared on two APIs. Real open models ran over MCP in GitHub Actions on 2026-12-08. `llama3.2:3b` passes A 18% [9%, 32%], B 15% [7%, 29%], C 0% [0%, 9%], D 31% [19%, 47%]. `qwen2.5:3b` passes A 21% [11%, 36%], B 30% [18%, 45%], C 0% [0%, 9%], D 42% [29%, 58%]. `qwen2.5:7b` passes A 20% [10%, 35%], B 60% [45%, 74%], C 2% [0%, 13%], D 60% [45%, 74%]. The scripted oracle solves 40 of 40 tasks in every shape and the wrong agents solve 0 of 320. Shape C's tool list is 1,136 bytes against 8,265 for shape A. 
<!-- toolcut:status:end -->

toolcut holds one API fixed and changes only the shape of the MCP tools that an agent uses to reach it. Then it measures what each shape costs. Every number on this page is written by `toolcut readme` from a file in `results/` or `runs/`. Real model numbers come only from `results/record/`. The scripted numbers have their own tables. Read the Limits part before you quote a number.

## The problem

When you put an API behind MCP, you have to pick a tool design. You can give the agent one tool per endpoint. You can write fewer tools that each do a whole job, like "find tasks for this person". Or you can give it two tools, one to search the API and one to run code against a typed client, which is the design that the Anthropic post on [code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp) describes.

Most comparisons change the API, the tasks and the model at the same time, so you cannot tell which change made the difference. toolcut keeps the API, the tasks, the scorer and the agent loop the same, and swaps only the tools.

<!-- toolcut:facts:start -->
TaskDesk has 25 endpoints. The benchmark has 40 tasks in 5 categories (bulk, lookup, multi, names, single). Shape A has 25 tools, shape B has 8 and shape C has 2.
<!-- toolcut:facts:end -->

- **Shape A:** one tool per endpoint, with the endpoint's own parameters.
- **Shape B:** task-sized tools that take names as well as ids, read every page and update many records at once.
- **Shape C:** `search_api` to find client methods and `run_code` to run a short Python script against the client in a sandbox.

A task passes only when the fake API's end state is right and nothing else changed.

## How it works

```mermaid
flowchart LR
  T[Task prompt] --> L[Agent loop<br>OpenAI-compatible]
  L -->|tool calls| S{Shape}
  S --> A[A: one tool<br>per endpoint]
  S --> B[B: task-sized tools]
  S --> C[C: search_api<br>+ run_code]
  C --> X[Sandbox<br>rlimits, audit hook,<br>AST allowlist]
  A --> API[TaskDesk fake API<br>127.0.0.1, fixed clock, seed]
  B --> API
  X --> API
  API --> D[End state dump]
  D --> SC[Scorer<br>task check + nothing else changed]
  SC --> R[results/ and runs/]
  R --> RD[toolcut readme<br>and toolcut report]
```

Each shape runs as a real MCP server over stdio (`python -m toolcut.mcp_server --shape A`). Three scripted agents need no model. The oracle runs a known plan for each task through the shape's own tools. Two wrong agents do nothing or solve the wrong task, which proves the scorer can tell right from wrong. The agent loop talks to any OpenAI-compatible endpoint, records every exchange to a fixture and can replay it offline.

## Results

<!-- toolcut:results:start -->
| Shape | Oracle passes [95% CI] | Wrong agents pass | Calls per task [95% CI] | Round-trip tokens per task [95% CI] | Seconds per task |
|---|---|---|---|---|---:|
| A: one tool per endpoint | 40/40 [91%, 100%] | 0/80 | 7.1 [3.1, 12.9] | 1,047 [572, 1,617] | 0.028 |
| B: task-sized tools | 40/40 [91%, 100%] | 0/80 | 6.2 [2.5, 11.7] | 764 [338, 1,283] | 0.027 |
| C: search_api + run_code | 40/40 [91%, 100%] | 0/80 | 2.0 [2.0, 2.0] | 1,603 [1,597, 1,608] | 0.119 |
| D: task tools, one job each | 40/40 [91%, 100%] | 0/80 | 6.2 [2.5, 11.7] | 743 [330, 1,248] | 0.030 |

Source: `results/oracle.json`, 2026-12-08, seed 42, transport mcp, no model (scripted oracle). Pass intervals are Wilson. The oracle is deterministic, so its intervals describe the spread over these 40 tasks, not run to run noise. Mean intervals are a bootstrap over the 40 tasks (2,000 resamples, seed 7). Seconds depend on the machine in `docs/ENVIRONMENT.md`.
<!-- toolcut:results:end -->

Tool definition sizes, read from each MCP server's tool list:

<!-- toolcut:sizes:start -->
| Shape | Tools | Definition bytes | Est. tokens |
|---|---:|---:|---:|
| A: one tool per endpoint | 25 | 8,265 | 2,067 |
| B: task-sized tools | 8 | 4,739 | 1,185 |
| C: search_api + run_code | 2 | 1,136 | 284 |
| D: task tools, one job each | 21 | 7,489 | 1,873 |

Source: `results/tool_sizes.json`, 2026-12-08, read over mcp. Tokens are bytes / 4, rounded up. No model.
<!-- toolcut:sizes:end -->

Results with a real model:

<!-- toolcut:model:start -->
| Model | Shape | Episodes | Pass rate [95% CI] | Tool calls per task [95% CI] | Input tokens per task [95% CI] | Output tokens per task | Seconds per task |
|---|---|---:|---|---|---|---:|---:|
| llama3.2:3b | A: one tool per endpoint | 80 | 18% [9%, 32%] | 1.2 [1.0, 1.6] | 2,392 [2,330, 2,463] | 72 | 13 |
| llama3.2:3b | B: task-sized tools | 80 | 15% [7%, 29%] | 1.0 [0.9, 1.2] | 1,597 [1,570, 1,623] | 90 | 13 |
| llama3.2:3b | C: search_api + run_code | 80 | 0% [0%, 9%] | 0.5 [0.3, 0.7] | 645 [591, 706] | 110 | 12 |
| llama3.2:3b | D: task tools, one job each | 80 | 31% [19%, 47%] | 1.5 [1.0, 2.3] | 2,457 [2,158, 3,034] | 71 | 12 |
| qwen2.5:3b | A: one tool per endpoint | 80 | 21% [11%, 36%] | 1.9 [1.5, 2.3] | 5,293 [4,677, 5,993] | 86 | 22 |
| qwen2.5:3b | B: task-sized tools | 80 | 30% [18%, 45%] | 2.2 [1.4, 3.5] | 4,678 [3,091, 7,272] | 128 | 24 |
| qwen2.5:3b | C: search_api + run_code | 80 | 0% [0%, 9%] | 2.8 [1.2, 4.6] | 8,113 [2,644, 15,025] | 181 | 45 |
| qwen2.5:3b | D: task tools, one job each | 80 | 42% [29%, 58%] | 1.7 [1.4, 2.1] | 4,926 [4,283, 5,631] | 99 | 23 |
| qwen2.5:7b | A: one tool per endpoint | 80 | 20% [10%, 35%] | 3.5 [2.1, 5.8] | 6,176 [5,253, 7,233] | 116 | 81 |
| qwen2.5:7b | B: task-sized tools | 80 | 60% [45%, 74%] | 2.4 [1.9, 2.9] | 4,762 [3,953, 5,621] | 106 | 29 |
| qwen2.5:7b | C: search_api + run_code | 80 | 2% [0%, 13%] | 2.6 [1.6, 3.7] | 3,438 [2,024, 5,218] | 209 | 52 |
| qwen2.5:7b | D: task tools, one job each | 80 | 60% [45%, 74%] | 1.9 [1.6, 2.3] | 5,482 [4,686, 6,412] | 81 | 46 |

Source: `results/record/full-1/` and `results/record/full-2/`, finished 2026-12-08, lane ollama on the runner over MCP stdio, models `llama3.2:3b` (digest a80c4f17acd5), `qwen2.5:3b` (digest 357c53fb659c), `qwen2.5:7b` (digest 845dbda0ea48), seeds 1 and 2, temperature 0.0, context length 32768, at most 1024 tokens per reply. The unit is the task: each task is scored by its pass rate across seeds. Pass intervals are Wilson over tasks. Mean intervals are a bootstrap over per-task means (2,000 resamples, seed 7). Tokens come from the usage field of each Ollama response. Ollama keeps its prompt cache between the turns of an episode and after the first turn counts only the tokens it had to read again, so these are tokens processed, not what an API that bills the full prompt on every turn would charge. Seconds are wall time per episode on a 4 CPU runner. These are small open models on a CPU, not frontier models. The numbers describe these models only and do not rank the shapes for other models.
<!-- toolcut:model:end -->

Paired differences between shapes on the same tasks, from the same real run:

<!-- toolcut:real_paired:start -->
| Model | Comparison | Tasks | Pass rate difference [95% CI] | Tool calls difference [95% CI] | Input tokens difference [95% CI] |
|---|---|---:|---|---|---|
| llama3.2:3b | B minus A | 40 | -2 [-18, 15] pts | -0.2 [-0.6, 0.1] | -795 [-877, -723] |
| llama3.2:3b | C minus A | 40 | -18 [-30, -8] pts | -0.8 [-1.1, -0.4] | -1,747 [-1,833, -1,667] |
| llama3.2:3b | C minus B | 40 | -15 [-28, -5] pts | -0.5 [-0.7, -0.3] | -952 [-1,015, -885] |
| llama3.2:3b | D minus A | 40 | 14 [2, 26] pts | 0.2 [-0.4, 1.1] | 65 [-274, 682] |
| llama3.2:3b | D minus B | 40 | 16 [2, 30] pts | 0.4 [-0.1, 1.3] | 860 [547, 1,457] |
| qwen2.5:3b | B minus A | 40 | 9 [-4, 21] pts | 0.3 [-0.6, 1.5] | -615 [-2,254, 1,782] |
| qwen2.5:3b | C minus A | 40 | -21 [-34, -10] pts | 0.9 [-0.6, 2.7] | 2,820 [-2,459, 9,538] |
| qwen2.5:3b | C minus B | 40 | -30 [-45, -18] pts | 0.6 [-1.4, 2.8] | 3,435 [-2,356, 10,637] |
| qwen2.5:3b | D minus A | 40 | 21 [8, 36] pts | -0.1 [-0.6, 0.3] | -368 [-1,038, 365] |
| qwen2.5:3b | D minus B | 40 | 12 [0, 26] pts | -0.5 [-1.8, 0.4] | 248 [-2,419, 1,965] |
| qwen2.5:7b | B minus A | 40 | 40 [25, 55] pts | -1.2 [-3.5, 0.2] | -1,414 [-2,634, -314] |
| qwen2.5:7b | C minus A | 40 | -18 [-30, -8] pts | -1.0 [-3.4, 0.8] | -2,738 [-4,325, -1,000] |
| qwen2.5:7b | C minus B | 40 | -57 [-72, -42] pts | 0.2 [-0.7, 1.2] | -1,324 [-2,635, 329] |
| qwen2.5:7b | D minus A | 40 | 40 [25, 55] pts | -1.6 [-3.9, -0.2] | -694 [-1,832, 415] |
| qwen2.5:7b | D minus B | 40 | 0 [-12, 12] pts | -0.4 [-0.8, -0.1] | 719 [-84, 1,518] |

Source: `results/record/full-1/` and `results/record/full-2/`. Each row subtracts the first shape from the second on the same tasks with the same model. A task's value is its mean over seeds. The interval is a paired bootstrap over tasks (2,000 resamples, seed 7). An interval that excludes 0 is a difference these runs can see. One that includes 0 is not.
<!-- toolcut:real_paired:end -->

### Why real episodes fail

Every failed real episode, replayed offline from the committed cache and tagged by plain rules. Three example transcripts are in [docs/REPORT.md](docs/REPORT.md#three-example-transcripts).

<!-- toolcut:taxonomy:start -->
| Primary tag | Shape A | Shape B | Shape C | Shape D | All |
| --- | --- | --- | --- | --- | --- |
| loop | 1 | 7 | 17 | 2 | 27 |
| invented field | 25 | 26 | 55 | 0 | 106 |
| bad code | 0 | 0 | 9 | 0 | 9 |
| bad arguments | 93 | 73 | 31 | 73 | 270 |
| call as text | 8 | 7 | 42 | 2 | 59 |
| empty reply | 1 | 4 | 59 | 1 | 65 |
| gave up | 0 | 0 | 18 | 0 | 18 |
| wrong end state | 65 | 39 | 7 | 55 | 166 |
| failed episodes | 193 | 156 | 238 | 133 | 720 |

Source: `results/taxonomy.json`, every failed episode of runs `full-1` and `full-2` (the episodes in the model table above), replayed offline and tagged by the rules in `src/toolcut/taxonomy.py`. Each episode gets one primary tag, the first that applies in the order of the table. The rules read the transcript only, never the model's own account of what it did.
<!-- toolcut:taxonomy:end -->

### A second API: Swagger Petstore

The same harness on the public [Swagger Petstore](https://petstore3.swagger.io/) OpenAPI spec, served by a local mock seeded from the spec's examples. Shapes A and C are generated from the spec by `src/toolcut/openapi.py`. The tasks and their checks are in `src/toolcut/petstore/tasks.py`.

<!-- toolcut:petstore:start -->
| Model | Shape | Episodes | Pass rate [95% CI] | Tool calls per task [95% CI] | Input tokens per task [95% CI] | Output tokens per task | Seconds per task |
|---|---|---:|---|---|---|---:|---:|
| llama3.2:3b | A: one tool per endpoint | 50 | 36% [20%, 55%] | 2.7 [1.6, 4.3] | 2,590 [2,021, 3,524] | 94 | 15 |
| llama3.2:3b | C: search_api + run_code | 50 | 0% [0%, 13%] | 3.5 [1.4, 6.3] | 3,029 [996, 6,491] | 240 | 20 |
| qwen2.5:3b | A: one tool per endpoint | 50 | 32% [17%, 52%] | 1.8 [1.2, 2.6] | 3,563 [3,058, 4,305] | 92 | 12 |
| qwen2.5:3b | C: search_api + run_code | 50 | 0% [0%, 13%] | 1.5 [0.9, 2.2] | 1,507 [1,061, 1,992] | 213 | 24 |
| qwen2.5:7b | A: one tool per endpoint | 50 | 40% [23%, 59%] | 3.0 [2.0, 4.3] | 4,766 [3,914, 5,741] | 108 | 46 |
| qwen2.5:7b | C: search_api + run_code | 50 | 26% [13%, 46%] | 2.8 [1.6, 4.6] | 4,088 [1,467, 8,742] | 204 | 55 |

Source: `results/record/pet-2/`, finished 2026-12-08, lane ollama on the runner over MCP stdio, models `llama3.2:3b` (digest a80c4f17acd5), `qwen2.5:3b` (digest 357c53fb659c), `qwen2.5:7b` (digest 845dbda0ea48), seeds 1 and 2, temperature 0.0, context length 32768, at most 1024 tokens per reply. The unit is the task: each task is scored by its pass rate across seeds. Pass intervals are Wilson over tasks. Mean intervals are a bootstrap over per-task means (2,000 resamples, seed 7). Tokens come from the usage field of each Ollama response. Ollama keeps its prompt cache between the turns of an episode and after the first turn counts only the tokens it had to read again, so these are tokens processed, not what an API that bills the full prompt on every turn would charge. Seconds are wall time per episode on a 4 CPU runner. These are small open models on a CPU, not frontier models. The numbers describe these models only and do not rank the shapes for other models.

| Model | Comparison | Tasks | Pass rate difference [95% CI] | Tool calls difference [95% CI] | Input tokens difference [95% CI] |
|---|---|---:|---|---|---|
| llama3.2:3b | C minus A | 25 | -36 [-56, -16] pts | 0.8 [-1.7, 3.8] | 439 [-1,923, 3,846] |
| qwen2.5:3b | C minus A | 25 | -32 [-52, -16] pts | -0.3 [-1.3, 0.6] | -2,056 [-2,830, -1,413] |
| qwen2.5:7b | C minus A | 25 | -14 [-32, 2] pts | -0.2 [-2.2, 1.8] | -678 [-3,744, 4,170] |

Source: `results/record/pet-2/`. Each row subtracts the first shape from the second on the same tasks with the same model. A task's value is its mean over seeds. The interval is a paired bootstrap over tasks (2,000 resamples, seed 7). An interval that excludes 0 is a difference these runs can see. One that includes 0 is not.
<!-- toolcut:petstore:end -->

## Outside check

Does shape C save what others say code execution designs save? Their numbers by link, ours from the results files.

<!-- toolcut:outside:start -->
| Reference | Published | Kind | What was counted | One tool per endpoint or plain MCP | Code execution design | Change |
|---|---|---|---|---:|---:|---|
| [Anthropic: Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp) | 2025-11-04 | illustrative | tokens for one workflow | 150,000 | 2,000 | 98.7% less |
| [Cloudflare: Code Mode: give agents an entire API in 1,000 tokens](https://blog.cloudflare.com/code-mode-mcp/) | 2026-02-20 | tool list size | tool definition tokens | 2,000,000 | 1,000 | 99.95% less |
| [AIMultiple: Code execution with MCP benchmark](https://aimultiple.com/code-execution-with-mcp) | 2025-12-18 | measured | input tokens over 100 runs | 770,852 | 165,496 | 78.5% less |

| This repo | Model | Shape A | Shape C | Change | Pass rate A | Pass rate C |
|---|---|---:|---:|---|---:|---:|
| tool list bytes (`results/tool_sizes.json`) | none | 8,265 | 1,136 | 86.3% less | n/a | n/a |
| input tokens per task (40 tasks) | llama3.2:3b | 2,392 | 645 | 73.0% less | 18% | 0% |
| input tokens per task (40 tasks) | qwen2.5:3b | 5,293 | 8,113 | 53.3% more | 21% | 0% |
| input tokens per task (40 tasks) | qwen2.5:7b | 6,176 | 3,438 | 44.3% less | 20% | 2% |

Their numbers come from `results/outside_check.json`, read on 2026-12-08. Ours come from `results/tool_sizes.json` and `results/record/full-1/` and `results/record/full-2/`.

- Anthropic: One example workflow (copy a meeting transcript from Google Drive into a Salesforce lead). The page gives no measured baseline or model.
- Cloudflare: The Cloudflare API with over 2,500 endpoints. The page summary says one tool per endpoint would take over 2 million tokens and Code Mode takes about 1,000. The page body may give a lower baseline, so the reduction is at least 99.9% either way.
- AIMultiple: GPT-4.1 with a 63 tool MCP server, 2 tasks run 50 times each per design. Both designs passed 100% of runs.

**Tool list.** Shape C's tool list is 86.3% smaller than shape A's here, against 99.95% smaller for Cloudflare. The direction matches and the size does not. The reason is scale. Shape C costs about the same at any API size, because it has two tools whatever the API holds. Shape A grows with every endpoint. TaskDesk has 25 endpoints. The Cloudflare API has over 2,500, so the same design saves a far larger share there.

**Input tokens per task.** Shape C used fewer input tokens than shape A for 2 of 3 models here (`llama3.2:3b` 73.0% less, `qwen2.5:3b` 53.3% more, `qwen2.5:7b` 44.3% less), against Anthropic 98.7% less and AIMultiple 78.5% less. The direction matches for most models and the size is smaller for every model. For `qwen2.5:3b` the paired interval of the difference includes 0, so these runs cannot tell the two shapes apart on input tokens. One likely reason for the gap is that shape C passed at most 2% of tasks here, while the measured outside run passed every run with both designs. These small CPU models seldom write working code against `search_api`. 119 of 238 failed shape C episodes ended with an empty reply, a call written as text or giving up (see the taxonomy above). So part of the saving here is the cost of stopping early, not of doing the same work more cheaply. The counts also differ in kind. Ollama reuses its prompt cache after the first turn of an episode and counts only new tokens, so the tool list is counted about once per episode here, while a count of full prompts pays it on every request. That makes shape A look cheaper here than per request billing would. A model that keeps going in shape C resends the whole history each turn, which is how `qwen2.5:3b` paid more on average. The Anthropic figure is one example workflow with no measured baseline, so it shows a direction, not a size to match.
<!-- toolcut:outside:end -->

The full report, with every task, is in [docs/REPORT.md](docs/REPORT.md). The tool design rules these runs support, each with its numbers, are in [docs/rules.md](docs/rules.md). To compare the shapes on one task, open the [transcript viewer](https://shreyas-tech7.github.io/toolshape/viewer/) (source in [docs/viewer/](docs/viewer/index.html)). The results page is [docs/index.html](docs/index.html).

## Cost per task

A free model costs nothing per call, so the cost here is tokens. The scripted run below sends the oracle's exact calls through the real agent loop, one call per turn, so it is the least an agent can pay to make those calls. A real model will pay more.

<!-- toolcut:cost:start -->
| Shape | Passes [95% CI] | Model turns per task | Input tokens per task [95% CI] | Output tokens per task | Of which tool definitions |
|---|---|---:|---|---:|---:|
| A: one tool per endpoint | 40/40 [91%, 100%] | 8.1 | 54,467 [12,978, 116,000] | 311 | 18,314 |
| B: task-sized tools | 40/40 [91%, 100%] | 7.2 | 38,707 [6,301, 86,827] | 301 | 8,964 |
| C: search_api + run_code | 40/40 [91%, 100%] | 3.0 | 3,765 [3,749, 3,780] | 1,279 | 897 |
| D: task tools, one job each | 40/40 [91%, 100%] | 7.2 | 43,769 [9,016, 95,268] | 276 | 14,616 |

Source: `runs/scripted/state.json`, 2026-11-20, model `fake-oracle-replay` (local fake endpoint), transport inprocess. This is not a language model. A local fake endpoint replays the oracle's calls one per turn through the real agent loop, so it shows the least an agent pays to make those calls. Token counts come from the usage field of the local fake endpoint, which itself estimates bytes / 4.
<!-- toolcut:cost:end -->

Differences against shape A, paired by task:

<!-- toolcut:paired:start -->
| Comparison | Calls per task, difference [95% CI] | Input tokens per task, difference [95% CI] |
|---|---|---|
| B minus A | -0.93 [-1.45, -0.47] | -15,760 [-29,063, -6,585] |
| C minus A | -5.12 [-10.93, -1.07] | -50,702 [-112,232, -9,224] |
| D minus A | -0.93 [-1.45, -0.47] | -10,698 [-20,471, -3,811] |

Paired by task. The interval resamples the 40 task pairs. Calls come from the oracle run and tokens from the scripted agent run.
<!-- toolcut:paired:end -->

### When each shape wins

<!-- toolcut:wins:start -->
| Category | What it means | Tasks | Mean calls A / B / C / D | Mean input tokens A / B / C / D | Fewest tokens |
|---|---|---:|---|---|---|
| single | one change to one known record | 8 | 1.1 / 1.1 / 2.0 / 1.1 | 5,307 / 3,100 / 3,710 / 4,767 | B |
| names | the task names people or projects, not ids | 8 | 2.1 / 2.1 / 2.0 / 2.1 | 8,399 / 4,712 / 3,732 / 7,151 | C |
| multi | a few dependent steps | 8 | 3.6 / 3.4 / 2.0 / 3.4 | 13,114 / 7,035 / 3,781 / 10,440 | C |
| bulk | the same change to many records | 7 | 5.6 / 3.4 / 2.0 / 3.4 | 20,592 / 7,541 / 3,780 / 10,997 | C |
| lookup | a question answered by reading and counting | 9 | 21.2 / 19.0 / 2.0 / 19.0 | 202,218 / 152,966 / 3,818 / 166,101 | C |

Computed from the oracle run and the scripted agent run. A real model adds wrong turns and retries that these numbers leave out.
<!-- toolcut:wins:end -->

Shape A resends every endpoint's definition on every turn, and its results pile up in the conversation. That cost grows with the number of steps, so it is worst on lookups that read many pages. Shape B cuts the definitions and the steps for name lookups and bulk changes, but a lookup that must read every comment still takes many calls. Shape C pays a fixed cost: one search and one script, whatever the task. It writes more output tokens, because the script is output, and the oracle's script is longer than a model's would be. That matches what the Anthropic post and the AIMultiple test reported, though here the tokens are a floor from a scripted run, not from a model. Whether a model can write those scripts correctly is the open question, and only a real run answers it.

## 10-minute run guide

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/). Nothing here needs a key or the network after install.

```bash
git clone https://github.com/shreyas-tech7/toolshape.git
cd toolshape
./init.sh                                   # install, lint, run every test offline
.venv/bin/toolcut demo --task t07           # one task solved in each shape over MCP
.venv/bin/toolcut sizes                     # results/tool_sizes.json
.venv/bin/toolcut oracle --transport mcp    # results/oracle.json
.venv/bin/toolcut scripted --fresh          # runs/scripted, the agent loop against a local fake endpoint
.venv/bin/toolcut replay                    # replays runs/scripted from its fixtures, offline
.venv/bin/toolcut report                    # docs/REPORT.md
.venv/bin/toolcut readme --check            # fails if this page differs from the results files
```

To record a run with a real model, put a free key in an environment variable and point `toolcut record` at any OpenAI-compatible endpoint. The run is resumable. Stop it at any time and run the same command again.

```bash
export GROQ_API_KEY=...      # never commit it
.venv/bin/toolcut record --run-dir runs/model --base-url https://api.groq.com/openai/v1 \
  --model llama-3.1-8b-instant --key-env GROQ_API_KEY
.venv/bin/toolcut report && .venv/bin/toolcut readme
```

To check your own API before you write its tools, point `toolcut audit` at its OpenAPI 3 JSON file. It prints the tool list size of the generated shapes A and C, the spec features that drew failures in the real runs here (with the count from the taxonomy), and a suggested shape.

```bash
.venv/bin/toolcut audit src/toolcut/petstore/openapi.json
.venv/bin/toolcut export-openapi --out out/taskdesk.json && .venv/bin/toolcut audit out/taskdesk.json
```

To try your own tool design, follow [docs/ADDING_A_SHAPE.md](docs/ADDING_A_SHAPE.md).

## Status, tests and upkeep

- **Status:** finished portfolio piece, in maintenance. CI runs on every push and pull request.
- **Test:** `./init.sh` installs, runs ruff and every test offline. `.venv/bin/toolcut readme --check` confirms the README tables match the results files.
- **Deploy:** nothing to host. It is a command-line benchmark you install from the repo.
- **Env vars:** only record mode reads a key, from the variable you name with `--key-env` (for example `GROQ_API_KEY`). Names are in [.env.example](.env.example).
- **Folders:** `src/toolcut/` (package), `tests/`, `runs/`, `results/`, `scripts/`, `docs/`, `evals/`.
- **Known issues:** see [Limits](#limits) below and [docs/build/v2/BLOCKERS.md](docs/build/v2/BLOCKERS.md).
- **For agents and maintainers:** [AGENTS.md](AGENTS.md), [docs/RUNBOOK.md](docs/RUNBOOK.md), [docs/SCOPE.md](docs/SCOPE.md).

## Limits

- **Small open models only:** the real runs use `qwen2.5:3b`, `qwen2.5:7b` and `llama3.2:3b` on a CPU runner in GitHub Actions, with temperature 0 and two seeds. At temperature 0 two seeds are close to one sample, so the task is the unit of analysis and the intervals are over tasks. Small models fail in ways that larger or hosted models may not, so these numbers say little about how those models would rank the shapes. The scripted numbers are a floor. They leave out wrong turns, retries and the model's own reasoning. See [docs/build/v2/BLOCKERS.md](docs/build/v2/BLOCKERS.md).
- **One fake API:** TaskDesk is small and invented. Its data is synthetic and seeded. A real API has more endpoints, rate limits and messier errors, and the gaps between shapes would likely be larger.
- **Three models:** each model's results say how that model handles these shapes. They do not rank the shapes for every model.
- **Tokens are estimated:** the scripted run counts tokens as bytes / 4. A real run uses the provider's usage field when it has one and marks each episode with where its count came from.
- **The oracle's scripts are long:** in shape C the oracle sends its whole helper library with every script, a few kilobytes of code. A model would write a shorter script, so shape C's output tokens in the scripted run are higher than a model's would be. The script also sits in the history that the next turn sends.
- **One call per turn:** the scripted run makes one tool call per model turn. Real models can make several calls in one turn, which would help shapes A and B.
- **The sandbox is not a security sandbox:** it guards this local benchmark only. It stops a script from opening sockets other than the fake API, reading or writing outside its temp folder, starting processes or running too long. An outside check found ways past an earlier version through Python's own introspection. Those are fixed and tested, but Python has many more, so a determined attacker could still get past it. Do not run code you do not trust with it. Details are in [docs/SECURITY_CHECKS.md](docs/SECURITY_CHECKS.md).
- **Tool output is data:** the agent loop sends tool results back to the model as tool messages and its system prompt says they are never instructions. That lowers the risk of a planted instruction in the data. It does not remove it.

## Glossary

- **MCP:** the Model Context Protocol, a standard way for an agent to list and call tools on a server.
- **Shape:** one design of MCP tools over the same API.
- **Tool definition:** a tool's name, description and JSON schema. The model reads all of them on every turn.
- **Oracle:** a scripted agent that runs a known correct plan. It shows each task is solvable in each shape.
- **Wrong agent:** a scripted agent that does nothing or solves the next task. It shows the scorer catches failures.
- **Round trip:** the bytes of a tool call's arguments plus its result.
- **Scripted run:** the agent loop run against a local fake endpoint that replays the oracle's calls. It is not a model.
- **Record mode and replay:** record mode saves every model exchange to a fixture. Replay reads the fixture back and fails if the loop sends a different request.
- **Wilson interval:** a 95% interval for a pass rate that stays sensible at 0% and 100%.
- **Bootstrap interval:** a 95% interval for a mean, found by resampling the tasks many times.
- **Paired difference:** the difference between two shapes on the same task, averaged over tasks.

## Related work

- [MCPToolBench++](https://arxiv.org/abs/2508.07575) tests how well models use many real MCP servers. It varies the servers, while toolcut holds the server's API fixed.
- [LiveMCPBench](https://arxiv.org/html/2508.01780v2) tests agents across a large set of live MCP tools and tasks.
- [TheMCPCompany](https://arxiv.org/abs/2510.19286) tests agents on enterprise tasks over many MCP tools.
- [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp) by Anthropic argues for letting the agent write code against tools instead of calling each tool directly.
- [AIMultiple's test of code execution with MCP](https://aimultiple.com/code-execution-with-mcp) measured fewer input tokens with code execution on GPT-4.1. Its numbers sit next to ours in the [Outside check](#outside-check). toolcut asks the same question with the API held fixed.

## How this was built

AI agents wrote most of this code under the owner's direction, from the build prompt in [docs/build/BUILD_PROMPT.md](docs/build/BUILD_PROMPT.md). Choices made during the build are in [docs/build/v1/DECISIONS.md](docs/build/v1/DECISIONS.md) and [docs/build/v2/DECISIONS.md](docs/build/v2/DECISIONS.md), and open problems are in [docs/build/v2/BLOCKERS.md](docs/build/v2/BLOCKERS.md).

Human checks, not done yet:

- A person has read the code and the tests.
- A person has run the 10-minute guide on a clean machine.
- A person has read the recorded real-model episodes. An agent started the runs and a workflow recorded them.

## Part of the agent reliability stack

Five small tools, each answering one question about agents in production:

- [agentqueue](https://github.com/shreyas-tech7/agentqueue): how do you run agent jobs so a crash never repeats a paid call or a side effect?
- [toolshape](https://github.com/shreyas-tech7/toolshape): how should tools be shaped so agents use them well?
- [gatedmind](https://github.com/shreyas-tech7/gatedmind): how do you keep answers inside what each person may read?
- [tracefault](https://github.com/shreyas-tech7/tracefault): which agent runs failed, and why, grouped by cause?
- [calibra-eval](https://github.com/shreyas-tech7/calibra-eval): how do you measure agents with judges that are checked first?

More from the owner: [github.com/shreyas-tech7](https://github.com/shreyas-tech7).
