# Changelog

## v0.2.0 (unreleased)

Real models, a fourth shape, a second API, an outside check and a public docs site.

- Real runs with three small open models from two families in GitHub Actions over MCP stdio, with replay caches committed and replayed offline in CI.
- Paired shape comparisons with a bootstrap over tasks, and a failure taxonomy of every failed real episode.
- Shape D, task tools with one job each, built from that taxonomy and measured the same way.
- A second API from the public Swagger Petstore OpenAPI spec, with shapes A and C generated from the spec.
- `toolcut audit` reads any OpenAPI 3 spec and prints tool list sizes, likely failure risks and a suggested shape. `toolcut export-openapi` writes TaskDesk as a spec.
- An Outside check against published numbers from Anthropic, Cloudflare and AIMultiple.
- A tool design rules page and a side-by-side transcript viewer, both built from the results files.
- A docs site built with mkdocs-material and deployed from Actions, with a design doc, a quickstart, a generated CLI reference and a record lane runbook.
- A release workflow that builds the package on a published GitHub release and publishes to PyPI only when the owner turns it on.
- The study kit updated for v2 in `docs/WALKTHROUGH.md` and `docs/INTERVIEW_QA.md`, and a Cowork hand-off in `docs/handoff/COWORK_PROMPT.md`.

The owner publishes the release and its tag. This file is written before the tag exists.

## v0.1.0-rc1 (2026-11-20)

Release commit: 84a5e62f4580d08cabb6747a2b6eb1a6ab52cec5.

First release candidate.

- TaskDesk, a fake project tracker API on 127.0.0.1 with a fixed clock and seeded data.
- Three MCP tool shapes over it: one tool per endpoint, task-sized tools, and search_api with run_code.
- A run_code sandbox with CPU, memory and wall time limits, an audit hook and an AST allowlist.
- Forty tasks in five categories with an end state scorer that also checks nothing else changed.
- An oracle that solves every task in every shape and two wrong agents that fail every task.
- An agent loop for OpenAI-compatible endpoints with record mode, fixtures and offline replay.
- A resumable record runner over task, shape and repeat.
- A report with intervals, paired differences, a per-task breakdown and a guide to when each shape wins.
- No run with a real model yet. See docs/build/v1/BLOCKERS.md.
