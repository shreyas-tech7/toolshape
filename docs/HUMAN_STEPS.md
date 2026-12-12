# Human steps

Steps that only the owner can do, in order. An agent may not merge, publish a release, publish to PyPI, enter a key, delete a branch or change repo settings.

Release commit: 84a5e62f4580d08cabb6747a2b6eb1a6ab52cec5.

That SHA is the v0.1.0-rc1 release commit on `main`. The v2 work sits on `upgrade/v2`. This repo is public, and every step below is free.

## 1. Send the five files the app could not

Session 4 put the typed source on `upgrade/v2` through the GitHub app, which stops at about 25 KB of file text per call (blocker B5 in `docs/build/v2/BLOCKERS.md`). Five files are still out: `src/toolcut/report.py`, `README.md`, `docs/REPORT.md`, `docs/WALKTHROUGH.md` and `docs/build/v2/DECISIONS.md`.

From a machine that has access, with the session workspace folder at hand, copy those five files into a checkout of the branch, then run the checks and push:

```bash
git fetch origin
git checkout -B upgrade/v2 origin/upgrade/v2
# copy the five files from the chat workspace folder: toolshape/src/toolcut/report.py, README.md,
# docs/REPORT.md, docs/WALKTHROUGH.md and docs/build/v2/DECISIONS.md
./init.sh                             # install, lint, every test offline
.venv/bin/python -m mypy --strict src/
.venv/bin/toolcut readme --check
git push origin upgrade/v2
```

Expect `480 passed, 1 skipped`, no mypy issues in 42 files, and `README matches the results files`.

## 2. Refresh pull request 5 and mark it ready

Pull request 5 is open and still a draft. Session 4 could not edit its body, because the GitHub app offered no way to update a pull request, so the body still describes the phase C and D work as local only. After step 1 lands and CI is green, edit the body and press "Ready for review".

## 3. Review and merge pull request 5

Open https://github.com/shreyas-tech7/toolshape/pull/5, read the diff and merge it with a merge commit, not a squash, so the branch history stays in `main`.

## 4. Check the Pages source

Settings, Pages, Source must be "GitHub Actions". `.github/workflows/pages.yml` builds the site with mkdocs-material and deploys it from Actions, and it runs only on `main` or by hand. After the first deploy, the transcript viewer link in the README works.

## 5. Check the first automated runs

- Actions, CI: green on `main` after the merge.
- Actions, CodeQL: green on the first run after the merge. It also runs every Monday.
- Actions, Scorecard: green on the first run after the merge. It also runs every Monday.
- Actions, record: the last run of the record lane committed its results.
- Insights, Dependency graph, Dependabot: it lists the pip ecosystem and the github-actions ecosystem.

## 6. Spot-check 20 labeled cases

Open `evals/cases.jsonl` and check 20 cases by hand. Each line has the code, the verdict the sandbox must give and a source.

## 7. Check the outside numbers

The README's Outside check compares shape C with public numbers from Anthropic, Cloudflare and AIMultiple. They are stored with their links and dates in `results/outside_check.json`. Open each link and confirm the figures. If you prefer the other Cloudflare baseline, change `before` in that file and run `.venv/bin/toolcut readme`.

## 8. Publish the release

Create a GitHub release with the tag `v0.2.0` from `main`. `.github/workflows/release.yml` builds the package, checks that the tag matches the version, and attaches the wheel and the sdist.

## 9. Publish to PyPI, only if you want it

The package name `toolcut` answered 404 on PyPI on 2026-12-08, so it was free then.

1. On pypi.org, add a pending trusted publisher for the project `toolcut`, this repo, the workflow `release.yml` and the environment `pypi`.
2. In this repo, Settings, Environments, create the environment `pypi` and give it yourself as a required reviewer.
3. In Settings, Secrets and variables, Actions, Variables, create the repository variable `PUBLISH_PYPI` with the value `true`.

`release.yml` publishes only when that variable is `true`. A PyPI version number cannot be reused once it is published.

## 10. Delete the merged branches

After the merge, delete `claude/build-toolshape`, `claude/project-thread-57d8sh`, `cleanup/2026-12` and any other branch that is fully merged. An agent may not delete a branch.

## 11. The GitHub page

- Upload `docs/social-preview.png` in Settings, General, Social preview.
- Set the description from `docs/GITHUB_ABOUT.md` and the topics from `docs/topics.txt`, one per line.
- Set the website to the Pages URL.
- Turn on Settings, Security, Private vulnerability reporting, so the button that `SECURITY.md` names exists.

## 12. Optional: free provider keys

The record lane needs no key, because it runs Ollama on the runner. If you want one hosted model as a larger reference point, add a free `GROQ_API_KEY`, `OPENROUTER_API_KEY` or `GEMINI_API_KEY` as a repo secret. Never commit a key.

## 13. Optional: rename the repo

The package and the command are `toolcut` and the repo is `toolshape`. Rename the repo in Settings, General if you want them to match. GitHub keeps a redirect. If you rename it, update the badge URLs and the clone link in the README.
