# Same API, different tools: what changes when you reshape MCP tools for small models

When you put an API behind MCP, you have to decide what the tools look like. You can give the agent one tool per endpoint. You can write fewer tools that each do a whole job. Or you can give it two tools, one to search a typed client and one to run code against it, which is the code execution design that Anthropic and Cloudflare have written about. We wanted to know how much that choice matters on its own, with everything else held still.

## The question

Most comparisons of tool designs change the API, the tasks and the model at the same time. Then nobody can say which change made the difference. We built toolcut to change one thing only. The API, the tasks, the scorer and the agent loop stay the same. Only the tools change.

## The setup

The API is TaskDesk, a small invented task tracker with [25 endpoints](../README.md#the-problem), served on localhost with a fixed clock and seeded data. There are [40 tasks](../README.md#the-problem) in five categories: single changes, tasks that name people instead of ids, multi step jobs, bulk changes and lookups that need reading and counting. A task passes only when the API's end state is right and nothing else changed.

We compared four shapes:

- **A:** one tool per endpoint, [25 tools](../results/tool_sizes.json).
- **B:** task sized tools that take names, read every page and update many records at once, [8 tools](../results/tool_sizes.json).
- **C:** `search_api` and `run_code`, [2 tools](../results/tool_sizes.json).
- **D:** task tools that each do one job, [21 tools](../results/tool_sizes.json). We designed D after reading how the models failed with A and B, so its results are in sample.

Before each shape met a model, a scripted oracle solved [40 of 40 tasks](results.md#oracle-and-wrong-agents-over-mcp) in it, and two deliberately wrong agents solved none. That told us every task was solvable in every shape and that the scorer could tell right from wrong.

The real runs used three small open models, `llama3.2:3b`, `qwen2.5:3b` and `qwen2.5:7b`, served by Ollama on the free CPU runners of GitHub Actions. Each model ran each task twice at temperature 0, over real MCP servers on stdio. Shapes A, B and C ran in one recorded run. Shape D, which we designed after reading that run, ran in a second one with the same models and settings. Every model exchange was recorded, so both runs replay offline ([the first](../results/record/full-1/), [the second](../results/record/full-2/)) and anyone can check them without a key.

## What the real numbers show

Shape D beat shape A for all three models. On the same tasks, D passed [14 points more](../README.md#results) for `llama3.2:3b`, [21 points more](../README.md#results) for `qwen2.5:3b` and [40 points more](../README.md#results) for `qwen2.5:7b`. All three intervals exclude 0.

Shape B was the surprise in the middle. For `qwen2.5:7b` it matched D at [60%](../README.md#results), and the two are indistinguishable on these tasks. For the smaller models B helped less. With `llama3.2:3b`, B and A are within noise of each other, and only D pulled ahead.

Shape C collapsed. On TaskDesk the best model passed [2%](../README.md#results) of tasks with C, against [20%](../README.md#results) with A. Its tool list is [86.3% smaller](../README.md#outside-check) than A's, [1,136 bytes](../results/tool_sizes.json) against [8,265](../results/tool_sizes.json), but a small tool list does not help if the model cannot write the script.

Why? We replayed every failed episode and tagged it with plain rules that read only the transcript. Of the [238 failed shape C episodes](results.md#why-real-episodes-fail), [119](../README.md#outside-check) ended with an empty reply, a tool call written as plain text or the model giving up. Across all shapes, the most common failure was bad arguments, in [270 of 720](results.md#why-real-episodes-fail) failed episodes. Shape D had the fewest failed episodes, [133](results.md#why-real-episodes-fail) against [193](results.md#why-real-episodes-fail) for shape A.

## A second API

TaskDesk is ours, so we also ran the public Swagger Petstore spec, which tests the shapes on an API we did not design. There we can only generate shapes A and C from the spec, since B and D need hand written tools. Shape C did better there. `qwen2.5:7b` passed [26%](../README.md#a-second-api-swagger-petstore) with C against [40%](../README.md#a-second-api-swagger-petstore) with A, and that difference has an interval that includes 0. The two smaller models still passed [0%](../README.md#a-second-api-swagger-petstore) with C. So the collapse is not only about TaskDesk, but for the largest model it is less complete on Petstore. We do not know why yet.

## What surprised us

We expected shape C to save the most tokens, since published numbers for code execution designs claim large savings. Its tool list really is small. But the token counts per task tell a messier story. Shape C used [73.0% fewer](../README.md#outside-check) input tokens than A for `llama3.2:3b`, and [53.3% more](../README.md#outside-check) for `qwen2.5:3b`, a difference whose interval includes 0. For `llama3.2:3b` part of the saving came from stopping early, not from doing the same work more cheaply: it passed [0%](../README.md#results) of tasks with C, and many shape C episodes ended with an empty reply or a call written as text.

We also learned something about the counter itself. Ollama keeps its prompt cache between the turns of an episode and after the first turn reports only the new tokens. One recorded episode shows a first turn of [2,074 prompt tokens and a second of 282](../results/record/full-1/llama3.2-3b-s1/fixtures.json.gz) with the tool list unchanged. So our token numbers are tokens processed, not what an API that bills the full prompt on every turn would charge. That makes the big tool lists of shapes A and D look cheaper here than they would be on a hosted API. We say so next to every token table.

The third surprise was how much small changes to B mattered for the smallest model. D is B with a few fixes taken from the failure tags: each action gets its own tool instead of one tool with an action argument, ids sent as strings and lists sent as JSON text are accepted, an unknown argument gets an error that lists the arguments the tool takes, and a not found error names the tool that lists the real ids. D passed [16 points more](../README.md#results) than B for `llama3.2:3b`, an interval that excludes 0. For `qwen2.5:7b` the gain was [0 points](../README.md#results). We measured the bundle, not each change, so we cannot say which fix did the work. None of it needs a new protocol.

## Limits

These are small models on a CPU. They fail in ways larger models may not, so our numbers do not rank the shapes for frontier models. At temperature 0 two seeds are close to one sample, so we treat the task as the unit and report intervals over tasks. TaskDesk is small and invented. Shape D was designed from TaskDesk failures, so its TaskDesk lead is in sample. The sandbox behind `run_code` guards a local benchmark and is not a security boundary.

## What to try next

We would like to run one larger open model through a free hosted endpoint, to see whether shape C's collapse is about model size. We would like to hand write B and D style tools for Petstore, which would test D out of sample. And we want a second token measure that sums the full prompt of every turn from the replayed requests, so the token tables can show what per request billing would charge. These are open as issues and in [docs/PROPOSALS.md](PROPOSALS.md).

If you design tools for agents, the short version is this. Start from tools sized to the jobs people do, then watch where the model fails, and reshape the tools around those failures. Accept names, give each action its own tool and make errors list what the tool takes. For small models, do not expect a code execution design to save you until the model can reliably write the code.

Every number above links to the file or generated table it came from. The full tables are in the [README](../README.md#results), [docs/results.md](results.md) and [docs/REPORT.md](REPORT.md), and the [transcript viewer](viewer/index.html) shows each shape on each task.
