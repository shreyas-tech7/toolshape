# More results

The main real model results are on the [README](../README.md#results). This page holds the detail: why real episodes failed, and the scripted runs with no language model, which show that every task can be solved in every shape and the least an agent pays to make the oracle's calls. Every number here is written by `toolcut readme` from a file in `results/` or `runs/`.

## Why real episodes fail

Every failed real episode, replayed offline from the committed cache and tagged by plain rules. Three example transcripts are in [REPORT.md](REPORT.md#three-example-transcripts).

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

## Oracle and wrong agents over MCP

The oracle runs a known plan for each task through the shape's own tools. Two wrong agents do nothing or solve the wrong task, which shows the scorer can tell right from wrong. Round trip tokens are the bytes of a tool call's arguments plus its result, divided by 4.

<!-- toolcut:results:start -->
| Shape | Oracle passes [95% CI] | Wrong agents pass | Calls per task [95% CI] | Round-trip tokens per task [95% CI] | Seconds per task |
|---|---|---|---|---|---:|
| A: one tool per endpoint | 40/40 [91%, 100%] | 0/80 | 7.1 [3.1, 12.9] | 1,047 [572, 1,617] | 0.028 |
| B: task-sized tools | 40/40 [91%, 100%] | 0/80 | 6.2 [2.5, 11.7] | 764 [338, 1,283] | 0.027 |
| C: search_api + run_code | 40/40 [91%, 100%] | 0/80 | 2.0 [2.0, 2.0] | 1,603 [1,597, 1,608] | 0.119 |
| D: task tools, one job each | 40/40 [91%, 100%] | 0/80 | 6.2 [2.5, 11.7] | 743 [330, 1,248] | 0.030 |

Source: `results/oracle.json`, 2026-12-08, seed 42, transport mcp, no model (scripted oracle). Pass intervals are Wilson. The oracle is deterministic, so its intervals describe the spread over these 40 tasks, not run to run noise. Mean intervals are a bootstrap over the 40 tasks (2,000 resamples, seed 7). Seconds depend on the machine in `docs/ENVIRONMENT.md`.
<!-- toolcut:results:end -->

## Paired differences against shape A

<!-- toolcut:paired:start -->
| Comparison | Calls per task, difference [95% CI] | Input tokens per task, difference [95% CI] |
|---|---|---|
| B minus A | -0.93 [-1.45, -0.47] | -15,760 [-29,063, -6,585] |
| C minus A | -5.12 [-10.93, -1.07] | -50,702 [-112,232, -9,224] |
| D minus A | -0.93 [-1.45, -0.47] | -10,698 [-20,471, -3,811] |

Paired by task. The interval resamples the 40 task pairs. Calls come from the oracle run and tokens from the scripted agent run.
<!-- toolcut:paired:end -->

## When each shape wins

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

The full report, with every task, is in [REPORT.md](REPORT.md).
