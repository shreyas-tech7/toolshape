# Tooling

Tools used in the v2 upgrade. All are free, need no key and come from public repos.

| Tool | Use | Installed with | State |
| --- | --- | --- | --- |
| graphify | code graph for orientation | `uv tool install graphifyy` | installed |
| pip-audit | dependency vulnerabilities | `uv tool install pip-audit` | installed |
| zizmor | workflow security lint | `uv tool install zizmor` | installed |
| pre-commit | commit hooks | `uv tool install pre-commit` | installed |
| gitleaks | secret scan | `go install github.com/zricethezav/gitleaks/v8@latest` | installed |
| actionlint | workflow lint | `go install github.com/rhysd/actionlint/cmd/actionlint@latest` | installed |
| pytest-cov | coverage | dev extra | installed in `.venv` |

Later phases add hypothesis, mutmut, mypy, build and twine to the dev extra, and mkdocs-material for the docs site. Each is added when a feature uses it.
