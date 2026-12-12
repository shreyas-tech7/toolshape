# Data

Every dataset and outside file this repo uses, with its source, license and revision. Synthetic data made by this repo is listed too, so nothing is left unexplained.

| Dataset | Source | License | Revision | Where |
| --- | --- | --- | --- | --- |
| Swagger Petstore OpenAPI spec | https://petstore3.swagger.io/api/v3/openapi.json | Apache 2.0 (stated in the spec's `info.license`) | spec version 1.0.27, file sha256 `00441c05add60f28da55eb4563d3fb6bbda364ba8eb7b381e2e2c98613005c82` | `src/toolcut/petstore/openapi.json` |
| TaskDesk | made by this repo | MIT, like the code | the code at each commit | `src/toolcut/taskdesk/` |
| Petstore seed rows | made by this repo from the spec's example values | MIT, like the code | the code at each commit | `src/toolcut/petstore/db.py` |

## Notes

- The Petstore spec is copied unchanged. `tests/test_second_api.py` checks its sha256 and its license field, so an edit to the file fails the build.
- Apache 2.0 allows redistribution of the spec and of results derived from it, with the license kept. The license name and URL stay inside the vendored file.
- The Petstore tasks, checks and seed rows are this repo's own work. No model wrote them.
- The outside numbers in `results/outside_check.json` are short figures copied from public pages, each with its link and date. No page text is stored.
