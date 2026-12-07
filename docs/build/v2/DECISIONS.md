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
- The request and matrix code is the module `toolcut.record_request` and the merge code is `toolcut.record_collect`, not scripts, so both are tested as package code. The workflow calls them with `python -m`.
- Every request value is checked before any job starts: the run id, tags and families have a fixed character set, and repeated seeds, shapes or colliding job names are refused. Matrix values reach shell steps only through `env`.
- `record.yml` pins `ollama/ollama` to tag `0.40.21` and its manifest digest. Actions are pinned by commit SHA (checkout v7.0.1, setup-python v7.1.0, cache v6.1.0, upload-artifact v7.0.2, download-artifact v8.0.2). The SHAs were read with `git ls-remote` on the public `actions/*` repos, which is read only.
- `OLLAMA_CONTEXT_LENGTH` is 32768 and each reply is capped at 1,024 tokens (`max_tokens`). Both are in `record/request.json` and stored in each run's meta.
- The collect job commits the regenerated README, report, site and social preview with the results, so the repo stays consistent. A push by the workflow token does not start CI, so the next push by this session does.
- One reviewer subagent covered R01 to R04 and P01 together instead of one per feature, to save cost. It found 7 items, all fixed: upload overwrite on re-run, collect skipped on cancel, authenticated fetch, token limited to the commit step, run ids `.` and `..`, duplicate job names, untagged model digests.
- A hung test created `runs/model/state.json` and it was committed by mistake in R03. It was removed in the next commit. `test_record_needs_key_env` no longer writes anything because `--key-env` is checked first.
- Recorded runs replayed on Python 3.13 with 3 differing items out of 720 (2 in `qwen2.5-7b-s1`, both shape C, and 1 in each `llama3.2-3b` run). The records were made under Python 3.11 in CI. Two Python text differences leaked into the request that the model sees next. In shape C the wrapper function's qualified name (Python 3.12 inlines comprehensions) is now pinned in `sandbox.py`. In every shape the "Did you mean" hint that 3.13 adds to a wrong keyword TypeError is dropped in `shapes/base.py`. Both changes keep the text the models saw in the records. All 6 full runs and the pilot now replay with 0 differences on 3.11 and 3.13. The leaked internal name in the shape C error text is a candidate to hide later, which would need a new record.
