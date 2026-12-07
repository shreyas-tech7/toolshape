# Decisions (v2)

One line each, newest last.

- Session 1 used the existing clone at `/home/claude/toolshape` because the repo tools named in the task were not offered and the repo was already attached and in scope.
- `tests/test_repo_quality.py` skips `UPGRADE_PROMPT.md` in the prose rules, the same as `BUILD_PROMPT.md`, because the brief is a frozen input that must not be edited.
- `scripts/make_social_preview.py --check` compares decoded pixels, not compressed bytes, because zlib output differs between Python builds (3.13 here, 3.11 in CI) and the old check failed for a reason unrelated to the content.
- Existing v1 files hold the owner's first name (README, `pyproject.toml`, v1 notes). The v2 rule is to say "the owner". New files follow it. Existing mentions are cleaned in phase C (S09), and `pyproject.toml` authors becomes "the toolcut authors" in the 0.2.0 version bump.
- Extra feature ids `R01` and up cover the record lane, because the brief's S and P items do not name its parts.
- Models for the record lane: `qwen2.5:3b` and `llama3.2:3b`. Both tags exist in the Ollama registry and both are listed with tool support. They fit about 15 to 40 tokens per second on 4 CPUs, so 40 tasks in 3 shapes finish inside the time budget. A 7B model would be a later add-on, not the base.
- The Ollama server runs from a pinned `ollama/ollama` container image on the runner. Docker Hub lists `0.40.21` as `latest` on 2026-12-04, so that tag is the pin.
- A first pilot run on 6 tasks checks speed and the pipeline before the full run.
