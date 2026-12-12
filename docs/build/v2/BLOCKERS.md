# Blockers (v2)

## B1. Outside-check pages could not be read (resolved in session 2)

- What happened: in session 1 a fetch of the Anthropic post on code execution with MCP and of the AIMultiple test returned `PROVENANCE_REQUIRED`, and nothing was filled in from memory.
- Resolution: in session 2 all four pages were read. The numbers, links and publication dates are in `results/outside_check.json`, and the README's Outside check is generated from it.
- Left for the owner: the Cloudflare page gives two baselines for one tool per endpoint. The file uses the summary figure and the README says the reduction is at least 99.9% either way. The owner may open the page and pick one. This is in `docs/HUMAN_STEPS.md`.

## B2. Session 3 could not push (open, kept for the record)

- What happened: `git push -u origin upgrade/v2` failed with `fatal: could not read Username for 'https://github.com': No such device or address`. There is no credential helper, no token in the environment and no `gh` binary.
- What was done instead: session 3 committed on a local branch and named `v2-phase-cd.patch`, but neither the commits nor the patch file reached the repo.
- Lesson for every later session: work that only exists in one sandbox is lost. Write the patch into the chat workspace folder before the session ends.

## B5. No git credentials, and the app write path is one file per call (open, session 4)

- What happened: `git push -u origin upgrade/v2` fails with the same error as B2. The GitHub app does work, but each call carries the full text of one file, so about 395 KB of changed source and docs cannot all be sent from a session that must also write the final report.
- What was done instead: the small files went to the branch through the app, and the rest is committed on the session workspace branch and written to `v2-session4.patch` at the root of the chat workspace folder (177 KB, sha256 3a86adad1cefb2be8e279d130344086af2abad91fc71edbe108e21007000913e). The patch applies cleanly to `origin/upgrade/v2` at `3c0c948`, checked with `git apply --check` on a clean worktree of that commit.
- Consequence for the branch: S03, S05, S11, P10 and S12 stay false. Their `passes` flags are still false in `feature_list.json`, so no file on the branch claims otherwise.
- Fallback and manual step: `docs/HUMAN_STEPS.md` step 1 applies the patch or pushes the workspace branch. Nothing was force pushed, no history was rewritten and no branch was deleted.

## B6. Pull request 5 is still a draft (open, session 4)

- PR 5 is open into `main` and still a draft. Its body describes the phase C and D work as local only and points at `v2-phase-cd.patch`, which was never in the repo. The body was rewritten in this session but the draft state stays until phase D passes. Marking it ready while S03 to S12 fail would be a false claim.
