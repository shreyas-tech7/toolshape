"""Property tests for the statistics code and for the shape generator (S05).

The statistics side checks the invariants a reviewer would ask for: an interval must bracket the
point estimate, and a paired difference must flip sign when the two sides swap. The shapes side
checks that every generated tool list is well formed and stable, whichever order the tools come in.
"""

from __future__ import annotations

import json
from math import ceil

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from toolcut.metrics import bootstrap_mean, paired_diff, wilson
from toolcut.sessions import InProcessSession
from toolcut.shapes import SHAPES

HYP = settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])


@HYP
@given(st.integers(min_value=0, max_value=400), st.integers(min_value=1, max_value=400))
def test_wilson_interval_brackets_the_share(k, n):
    k = min(k, n)
    lo, hi = wilson(k, n)
    assert 0.0 <= lo <= hi <= 1.0
    assert lo - 1e-12 <= k / n <= hi + 1e-12


@HYP
@given(st.lists(st.floats(min_value=0, max_value=1000, allow_nan=False, allow_infinity=False), min_size=2, max_size=40))
def test_bootstrap_interval_brackets_the_mean(values):
    mean, lo, hi = bootstrap_mean(values, n=200, seed=3)
    assert lo <= mean <= hi
    assert mean == pytest.approx(sum(values) / len(values))


@HYP
@given(st.lists(st.floats(min_value=-100, max_value=100, allow_nan=False, allow_infinity=False), min_size=2, max_size=30))
def test_paired_diff_flips_sign_when_the_sides_swap(values):
    flipped = list(reversed(values))
    m, lo, hi = paired_diff(values, flipped, n=200, seed=5)
    m2, lo2, hi2 = paired_diff(flipped, values, n=200, seed=5)
    assert m + m2 == pytest.approx(0.0)
    assert lo <= m <= hi and lo2 <= m2 <= hi2


@HYP
@given(st.integers(min_value=1, max_value=30), st.floats(min_value=0, max_value=50, allow_nan=False))
def test_paired_diff_refuses_lists_of_different_length(n, value):
    with pytest.raises(ValueError):
        paired_diff([value] * n, [value] * (n + 1))


@pytest.mark.parametrize("key", sorted(SHAPES))
def test_every_shape_publishes_well_formed_tools(api, key):
    """Each shape's tool list is a JSON-safe list of named tools with an object schema."""
    tools = InProcessSession(key, api.url).list_tools()
    assert tools
    names = [t["name"] for t in tools]
    assert len(names) == len(set(names))
    for tool in tools:
        assert tool["name"] and isinstance(tool.get("description", ""), str)
        assert tool["inputSchema"]["type"] == "object"
        assert json.loads(json.dumps(tool, sort_keys=True)) == tool


def test_tool_bytes_match_the_estimate_from_the_same_list(api):
    """The estimate the report uses is bytes / 4 rounded up, for every shape, from the same list."""
    from toolcut.report import est

    for key in sorted(SHAPES):
        tools = [{"name": t["name"], "description": t.get("description", ""), "inputSchema": t["inputSchema"]}
                 for t in InProcessSession(key, api.url).list_tools()]
        n = len(json.dumps(tools, separators=(",", ":"), sort_keys=True).encode())
        assert est(n) == ceil(n / 4)
