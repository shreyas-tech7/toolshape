# Proposals

Ideas that came up during the v2 upgrade and were left out of its scope. Each one names the file it would change and why it matters.

## 1. Count full prompts per turn, next to Ollama's counts

Tracked in [issue 9](https://github.com/shreyas-tech7/toolshape/issues/9).

Ollama reuses its prompt cache after the first turn of an episode and then reports only the new tokens. So the real tables count tokens processed, not what a hosted API that bills the full prompt each turn would charge. The replay already rebuilds every request, so `src/toolcut/taxonomy.py` (its replay helper) could sum the bytes of each full request and the report could show both measures side by side.

## 2. Shapes B and D for the Petstore API

Only shapes A and C can be generated from a spec, so Petstore has no task tools. Hand writing B and D style tools for Petstore (in `src/toolcut/petstore/`) would test the shape D result out of sample, since D was designed from TaskDesk failures.

## 3. Pair seeds, not only tasks, in the real paired table

Tracked in [issue 8](https://github.com/shreyas-tech7/toolshape/issues/8).

`report.real_paired_table` averages each task over the seeds each shape has. Every run so far has both seeds for every shape, but a partial run would compare different seed sets. Restrict pairs to (task, seed) present in both shapes.

## 4. A merge rank that ignores failed items

Tracked in [issue 7](https://github.com/shreyas-tech7/toolshape/issues/7).

`report.record_run` ranks a run's cell by how many tasks it holds, counting failed or pending items. A newer run with many failed items could replace a complete older one. Count only done items.

## 5. Complete the write tool list in the taxonomy

Tracked in [issue 6](https://github.com/shreyas-tech7/toolshape/issues/6).

`WRITE_PREFIXES` in `src/toolcut/taxonomy.py` misses shape D's `edit_comment` and shape B's writes through the `projects` and `users` tools. It only changes secondary tags today, but the "gave up" rule depends on it.

## 6. A larger model through a free hosted endpoint

All real runs use small models on a CPU. One run with a larger open model on a free tier (record mode already supports any OpenAI compatible endpoint) would show whether shape C's collapse is about model size.
