# Security

## Reporting a problem

Please report a security problem privately through GitHub's "Report a vulnerability" button on the Security tab of this repository. Do not open a public issue for it. The owner aims to answer within a week.

## What is in scope

- The `run_code` sandbox in `src/toolcut/sandbox.py`. It is a benchmark guard, not a security sandbox: it limits CPU, memory, wall time, imports and network for scripts that a model writes against the local fake API. A way to make it reach the network, read files outside its working folder or run past its limits is a bug worth reporting.
- The MCP servers in `src/toolcut/mcp_server.py`. They refuse an API URL that is not local.
- The GitHub workflows in `.github/workflows/`, which are pinned by SHA and run with the least permissions they need.

## What is out of scope

- Running `toolcut` against a real API or with untrusted models outside a throwaway machine. Do not do that.
- The fake APIs (TaskDesk and the Petstore mock). They hold synthetic data and bind to 127.0.0.1 only.

See `docs/SECURITY_CHECKS.md` for the checks that run in CI.
