# Prompt for Claude Cowork

Read AGENTS.md in the project root before you do anything. Then read `docs/HUMAN_STEPS.md`.

## What this is

The repo is https://github.com/shreyas-tech7/toolshape , a benchmark called toolcut. Branch `upgrade/v2` holds the work for version 0.2.0 and pull request #5 carries it into `main`. Another agent wrote the code and the docs. Your job is the small set of browser steps that need a signed-in session.

## What you may do

Only these steps, and only when the owner is signed in.

1. Check the Actions tab at https://github.com/shreyas-tech7/toolshape/actions . Report which workflows ran on `main` and which are green. The expected names are CI, CodeQL, Scorecard, record and Pages. A workflow that never ran is a finding, not a pass.
2. Check the Pages tab at https://github.com/shreyas-tech7/toolshape/settings/pages . Report the Source setting. Set it to "GitHub Actions" only if the owner asks. Then open https://shreyas-tech7.github.io/toolshape/ and confirm that the home page, the quickstart, the results page and the transcript viewer at https://shreyas-tech7.github.io/toolshape/viewer/ load without an error.
3. Check the Security tab at https://github.com/shreyas-tech7/toolshape/security and the Dependabot page at https://github.com/shreyas-tech7/toolshape/security/dependabot . Report open alerts and whether CodeQL and Dependabot are switched on.
4. Check the Insights tab at https://github.com/shreyas-tech7/toolshape/pulse and report the traffic and the recent activity in one short paragraph.
5. Upload `docs/social-preview.png` at https://github.com/shreyas-tech7/toolshape/settings under Social preview.
6. Set the About box. Use the description in `docs/GITHUB_ABOUT.md`, the website https://shreyas-tech7.github.io/toolshape/ and the topics in `docs/topics.txt`, one per line.
7. Check that the docs site renders the pages named in `site/mkdocs.yml`, and that the links to `README.md` and to `results/` on the site work.

## What you must never do

Do not merge the pull request. Do not publish a release. Do not publish to PyPI. Do not enter, copy or store a key or a secret. Do not delete a branch. Do not sign in as the owner. Do not pay for anything. Do not open a new pull request. Ask the owner first for any step that is not on the list above.

Do not ask other questions. If something is unclear, write your assumption in the report and continue.

## Report

Do not stop without a report. The report has four parts.

1. What you checked, with the result of each step.
2. What you changed, if anything, in the browser.
3. What is still open, and which step in `docs/HUMAN_STEPS.md` covers it.
4. What you could not check, and why.

## Next Claude Code prompt

```
Read AGENTS.md, then docs/build/v2/UPGRADE_PROMPT.md, and follow it. Resume from docs/build/v2/PROGRESS.md on branch upgrade/v2. Do not ask questions. Finish at least one whole phase.
```
