# Tool design rules

What the real runs in this repo say about shaping tools for an agent. Each rule is followed by the numbers behind it. The rules section is generated from the results files by `toolcut readme`, so it cannot drift from them.

<!-- toolcut:rules:start -->
Every number below comes from `results/record/full-1/` and `results/record/full-2/`, `results/tool_sizes.json` or `results/taxonomy.json`, and is rewritten by `toolcut readme`. Differences are paired over the same tasks with the same model, with a 95% bootstrap interval over tasks (2,000 resamples). These are small open models on a CPU. The rules are what held for them, not laws for every model. Shape D was designed from the failures of the first run on the same tasks, so every rule that leans on shape D is measured in sample. A new task set or a second API would test it out of sample.

## 1. Shape tools around the jobs people do, not around the endpoints.

Task tools with one job each (shape D) against one tool per endpoint (shape A), pass rate: `llama3.2:3b` +14 points [+2, +26], `qwen2.5:3b` +21 points [+8, +36], `qwen2.5:7b` +40 points [+25, +55].

## 2. Prefer one job per tool to an action argument, with errors that name the valid arguments.

Shape D splits each action of shape B into its own tool, and also accepts loose types and lists valid arguments in its errors, so this measures the bundle, not one change. Pass rate, D minus B: `llama3.2:3b` +16 points [+2, +30], `qwen2.5:3b` +12 points [+0, +26], `qwen2.5:7b` +0 points [-12, +12]. The interval excludes 0 for `llama3.2:3b`. For `qwen2.5:3b` and `qwen2.5:7b` these runs cannot tell the shapes apart.

## 3. A smaller tool list is not the goal on its own. Small models fail when they must write code to use the API.

Shape C's tool list is 86% smaller than shape A's (1,136 against 8,265 bytes), yet its best pass rate on TaskDesk with any model was 2%. Pass rate on TaskDesk, C minus A: `llama3.2:3b` -18 points [-30, -8], `qwen2.5:3b` -21 points [-34, -10], `qwen2.5:7b` -18 points [-30, -8]. Of the failed shape C episodes, 59 ended with an empty reply, 42 with a call written as text and 9 with code that crashed. On the second API (Petstore, `results/record/pet-2/`), which no shape was designed from, C minus A: `llama3.2:3b` -36 points [-56, -16], `qwen2.5:3b` -32 points [-52, -16], `qwen2.5:7b` -14 points [-32, +2]. The interval excludes 0 for `llama3.2:3b` and `qwen2.5:3b`. For `qwen2.5:7b` these runs cannot tell the shapes apart.

## 4. When a call has a wrong argument, say which arguments the tool takes.

Failed episodes whose first problem was an invented argument or field, of all failed episodes per shape: A 25 of 193, B 26 of 156, C 55 of 238, D 0 of 133. Shape D's errors list the valid arguments and it accepts ids sent as strings and lists sent as JSON text.

## 5. Expect wrong values even when the argument names are right.

Failed episodes whose first problem was a refused value (wrong type, missing, not found), of all failed episodes per shape: A 93 of 193, B 73 of 156, C 31 of 238, D 73 of 133. It was the most common first failure in shapes A, B, D. Shape D's error text and looser types removed invented arguments, and its not found errors name the tool that lists real ids, but guessed values remained.

## 6. Count the tool list as a cost paid on every request.

Shape A's tool list is about 2,067 tokens (bytes / 4) and shape C's about 284. An API that bills the full prompt pays it on every turn. In the scripted run (`runs/scripted/state.json`, the oracle's calls one per turn, counted as bytes / 4), tool definitions were 18,314 of 54,467 input tokens per task in shape A. Ollama's own counts in the real runs reuse a cache after the first turn, so they hide most of this repeat cost.
<!-- toolcut:rules:end -->

## How to use these rules

Start from the spec with `toolcut audit`, which flags the features that drew failures here. Then write task tools for the jobs the agent does most, one job per tool, with errors that say what the tool takes. Measure with your own model before you trust any rule above, because the models here are small and run on a CPU.
