# Blockers (v2)

## B1. Outside-check pages could not be read (open, fallback in use)

- What happened: a fetch of the Anthropic post on code execution with MCP and of the AIMultiple test returned `PROVENANCE_REQUIRED`. The permission prompt for those URLs got no answer in an unattended run. A web search returned titles and links with no numbers. Nothing was retried and no number was filled in from memory.
- Fallback: the outside check uses only numbers that are already quoted in the v1 README with their links (the AIMultiple test: 165K against 771K input tokens, 78.5% fewer, GPT-4.1 only). They are marked as not re-read in v2.
- Manual step: the owner opens both pages and confirms the quoted numbers, and adds the Anthropic and Cloudflare figures if wanted. This is listed in `docs/HUMAN_STEPS.md`.

Notes that are not blockers:
- `add_repo` and `register_repo_root` were not offered in the first session. The repo was already cloned at `/home/claude/toolshape` and inside the session's GitHub scope, so that clone was used.
- The GitHub releases page of `ollama/ollama` is outside this session's GitHub scope. The Ollama container image is pinned from Docker Hub instead.
