"""A second API: the public Swagger Petstore spec (OpenAPI 3.0, version 1.0.27, Apache 2.0), vendored as openapi.json.

OPS is read from the spec with toolcut.openapi, so shapes A and C for this API are generated, not written by hand."""

import json
from pathlib import Path

from ..openapi import ops_from_spec

SPEC_PATH = Path(__file__).with_name("openapi.json")
SPEC = json.loads(SPEC_PATH.read_text())
OPS = ops_from_spec(SPEC)
