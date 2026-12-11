# toolcut

toolcut holds one API fixed and changes only the shape of the MCP tools an agent uses to reach it. Then it measures what each shape costs in passes, tool calls, tokens and time, with real open models recorded in GitHub Actions and replayed offline.

![Terminal recording: toolcut replays one task of a recorded run in shapes A, B, C and D, offline](demo.svg)

## The four shapes

- **A:** one tool per endpoint, with the endpoint's own parameters.
- **B:** task sized tools that take names as well as ids, read every page and update many records at once.
- **C:** `search_api` to find client methods and `run_code` to run a short Python script against the client in a sandbox.
- **D:** shape B reshaped from the failures of the first real run, with one tool per job and errors that list what each tool takes.

## Where to go next

- [Quickstart](quickstart.md): install and run everything offline in about ten minutes.
- [Write up](writeup.md): what we found, in plain words.
- [Tool design rules](rules.md): the rules these runs support, each with its numbers.
- [More results](results.md) and the [full report](REPORT.md): every table, written from the results files.
- [Transcript viewer](viewer/index.html): compare the shapes on one task.
- [Design](DESIGN.md), [CLI reference](cli.md) and [Runbook](RUNBOOK.md).

The main real model tables are on the [README](https://github.com/shreyas-tech7/toolshape#results). Every number on these pages is written by `toolcut readme` or `toolcut report` from a file in `results/`.
