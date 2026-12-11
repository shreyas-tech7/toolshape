"""The second API: the public Swagger Petstore spec, a local mock seeded from its examples, tasks with checks written in code,
and shapes A and C generated from the spec."""

from __future__ import annotations

import hashlib
import json

import pytest

from toolcut.apis import make_shape, shape_keys
from toolcut.harness import run_episode
from toolcut.openapi import input_schema, ops_from_spec
from toolcut.petstore import OPS, SPEC, SPEC_PATH
from toolcut.petstore.db import seed
from toolcut.petstore.server import PetstoreServer
from toolcut.petstore.tasks import TASKS
from toolcut.sessions import InProcessSession, McpSession

SHA = "00441c05add60f28da55eb4563d3fb6bbda364ba8eb7b381e2e2c98613005c82"


@pytest.fixture(scope="module")
def pet():
    with PetstoreServer() as server:
        yield server


def test_spec_is_the_vendored_public_file():
    assert hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest() == SHA
    assert SPEC["openapi"].startswith("3.0")
    assert SPEC["info"]["title"].startswith("Swagger Petstore")
    assert SPEC["info"]["version"] == "1.0.27"
    assert SPEC["info"]["license"]["name"] == "Apache 2.0"


def test_seed_starts_from_the_spec_examples():
    pet_example = SPEC["components"]["schemas"]["Pet"]["properties"]
    s = seed()
    assert s["pets"][pet_example["id"]["example"]]["name"] == pet_example["name"]["example"]
    user_example = SPEC["components"]["schemas"]["User"]["properties"]
    assert any(u["username"] == user_example["username"]["example"] for u in s["users"].values())
    assert SPEC["components"]["schemas"]["Order"]["properties"]["id"]["example"] in s["orders"]


def test_at_least_20_tasks_with_code_checks():
    assert len(TASKS) >= 20
    assert len({t.id for t in TASKS}) == len(TASKS)
    assert len({t.category for t in TASKS}) >= 4
    assert all(callable(t.check) for t in TASKS)


def test_shape_a_has_one_generated_tool_per_operation(pet):
    tools = make_shape("A", pet.url, "petstore").list_tools()
    assert [t["name"] for t in tools] == [op.name for op in OPS]
    for t, op in zip(tools, OPS, strict=True):
        assert t["inputSchema"] == input_schema(op)
    assert ops_from_spec(json.loads(SPEC_PATH.read_text())) == OPS


def test_shape_c_is_search_and_run_code(pet):
    tools = make_shape("C", pet.url, "petstore").list_tools()
    assert sorted(t["name"] for t in tools) == ["run_code", "search_api"]
    hits = make_shape("C", pet.url, "petstore").call_tool("search_api", {"query": "order"})
    assert "placeOrder" in hits.text and "petstore." in hits.text


def test_petstore_offers_only_a_and_c():
    assert shape_keys("petstore") == ("A", "C")
    with pytest.raises(ValueError):
        make_shape("B", "http://127.0.0.1:1", "petstore")


@pytest.mark.parametrize("shape_key", ["A", "C"])
def test_oracle_passes_every_task_and_wrong_agents_fail(pet, shape_key):
    session = InProcessSession(shape_key, pet.url, "petstore")
    oracle = [run_episode(pet, session, t, shape_key, "oracle", "petstore") for t in TASKS]
    assert [(e.task, e.reasons, e.error) for e in oracle if not e.passed] == []
    for agent in ("noop", "swap"):
        wrong = [run_episode(pet, session, t, shape_key, agent, "petstore") for t in TASKS]
        assert sum(e.passed for e in wrong) == 0, [e.task for e in wrong if e.passed]


@pytest.mark.parametrize("shape_key", ["A", "C"])
def test_mcp_lists_the_generated_tools(pet, shape_key):
    with McpSession(shape_key, pet.url, api="petstore") as m:
        over_mcp = m.list_tools()
    local = InProcessSession(shape_key, pet.url, "petstore").list_tools()
    assert json.dumps(over_mcp, sort_keys=True) == json.dumps(local, sort_keys=True)


def test_mcp_call_reaches_the_mock(pet):
    pet.reset()
    with McpSession("A", pet.url, api="petstore") as m:
        ok = m.call("getPetById", {"petId": 10})
        bad = m.call("getPetById", {"petId": 999})
    assert not ok.is_error and json.loads(ok.text)["name"] == "doggie"
    assert bad.is_error and "not found" in bad.text


TOOL_LIST_SHA = {"A": "e80aabdc22904912b7b33405bb6a076399b84ec4b054edc16401c53f4dfcaaed",
                 "C": "a641bbe69e5b73a805516c9f96bc52f7fb7c7d2a0470922191bd751ba693b101"}


@pytest.mark.parametrize("shape_key", ["A", "C"])
def test_generated_tool_lists_are_pinned(shape_key):
    """The Petstore record cache matches requests byte for byte, so the generated tool lists must not drift.
    If this fails on purpose, record Petstore again."""
    tools = make_shape(shape_key, "http://127.0.0.1:1", "petstore").list_tools()
    digest = hashlib.sha256(json.dumps(tools, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
    assert digest == TOOL_LIST_SHA[shape_key]
