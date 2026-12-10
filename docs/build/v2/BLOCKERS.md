# Blockers (v2)

## B1. Outside-check pages could not be read (resolved in session 2)

- What happened: in session 1 a fetch of the Anthropic post on code execution with MCP and of the AIMultiple test returned `PROVENANCE_REQUIRED`, and nothing was filled in from memory.
- Resolution: in session 2 all four pages were read (Anthropic, two Cloudflare posts, AIMultiple). The numbers, links and publication dates are in `results/outside_check.json` and the README's Outside check is generated from it.
- Left for the owner: the Cloudflare page gives two baselines for one tool per endpoint (over 2 million tokens in its summary and a lower figure in its body). The file uses the summary figure and the README says the reduction is at least 99.9% either way. The owner may open the page and pick one. This is listed in `docs/HUMAN_STEPS.md`.

## B2. No GitHub credentials in the sandbox (open)

- What happened: `git push -u origin upgrade/v2` fails with `fatal: could not read Username for 'https://github.com': No such device or address`. There is no credential helper, no `GH_TOKEN` or `GITHUB_TOKEN` in the environment and no `gh` binary. The clone and fetch work because the repository is public.
- What was done instead: the work was committed on the local branch, the branch was read back with the GitHub app, and the pull request body was updated through the app. The phase C and D diff is also written to a patch file so the owner can apply it from a machine with credentials.
- Fallback: `docs/HUMAN_STEPS.md` step 2 gives the exact commands. Nothing in the repository was rewritten and no branch was force-pushed.

Notes that are not blockers:
- `add_repo` and `register_repo_root` were not offered in the first session. The repo was already cloned at `/home/claude/toolshape` and inside the session's GitHub scope, so that clone was used.
- The GitHub releases page of `ollama/ollama` is outside this session's GitHub scope. The Ollama container image is pinned from Docker Hub instead.
