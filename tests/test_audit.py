"""`toolcut audit` on both APIs: sizes per generated shape, risks tied to the taxonomy, and a suggested shape."""

from __future__ import annotations

import json
from pathlib import Path

from toolcut.audit import BUDGET_SHARE, audit, find_risks, main
from toolcut.cli import main as cli_main
from toolcut.openapi import ops_from_spec
from toolcut.petstore import SPEC as PETSTORE
from toolcut.taskdesk.ops import OPS
from toolcut.taskdesk.spec import openapi_spec

ROOT = Path(__file__).resolve().parents[1]


def test_taskdesk_spec_round_trips_every_operation():
    ops = {o.name: o for o in ops_from_spec(openapi_spec())}
    assert sorted(ops) == sorted(o.name for o in OPS)
    for op in OPS:
        spec_op = ops[op.name]
        assert spec_op.method == op.method and spec_op.path == op.path
        assert {p.name for p in spec_op.params} == {p.name for p in op.params}
        assert {p.name for p in spec_op.params if p.required} == {p.name for p in op.params if p.required or p.where == "path"}


def test_audit_petstore():
    r = audit(PETSTORE, ROOT)
    assert r["spec"]["operations"] == len(ops_from_spec(PETSTORE))
    assert r["sizes"]["A"]["tools"] == r["spec"]["operations"] and r["sizes"]["C"]["tools"] == 2
    assert r["sizes"]["C"]["bytes"] < r["sizes"]["A"]["bytes"]
    titles = {x["title"]: x for x in r["risks"]}
    assert set(titles["ids the agent cannot list"]["ops"]) == {"getOrderById", "getUserByName"}
    assert {"addPet", "updatePet"} <= set(titles["nested objects or lists in the body"]["ops"])
    assert r["suggestion"]["shape"]


def test_audit_taskdesk():
    r = audit(openapi_spec(), ROOT)
    assert r["sizes"]["A"]["tools"] == len(OPS)
    titles = {x["title"] for x in r["risks"]}
    assert "ids the agent cannot list" not in titles  # every get_x has a list_x
    assert "integer ids in the path" in titles


def test_risk_counts_come_from_the_taxonomy():
    tax = json.loads((ROOT / "results" / "taxonomy.json").read_text())
    r = audit(PETSTORE, ROOT)
    for risk in r["risks"]:
        assert risk["seen"] == sum(e["primary"] == risk["tag"] for e in tax["episodes"])


def test_large_tool_list_suggests_c(tmp_path):
    big = {"openapi": "3.0.3", "info": {"title": "Big", "version": "1"},
           "paths": {f"/thing{i}/{{id}}": {"get": {"operationId": f"get_thing_{i}", "summary": "Get one thing with a long summary " * 3,
                                                  "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}]}}
                     for i in range(400)}}
    r = audit(big, tmp_path, context=32768)
    assert r["sizes"]["A"]["est_tokens"] > 32768 * BUDGET_SHARE
    assert r["suggestion"]["shape"] == "C"
    assert any(x["title"] == "shape A tool list over the budget" for x in r["risks"])
    assert r["evidence_runs"] == [] and all(x["seen"] == 0 for x in r["risks"])


def test_bare_operations_are_flagged():
    spec = {"openapi": "3.0.3", "paths": {"/x": {"post": {"operationId": "make_x"}}}}
    risks = find_risks(ops_from_spec(spec), 10, 1000, spec)
    assert [x["title"] for x in risks] == ["operations with no summary"]


def test_cli_text_and_json(tmp_path, capsys):
    assert cli_main(["audit", "src/toolcut/petstore/openapi.json"]) == 0
    out = capsys.readouterr().out
    assert "shape A:" in out and "shape C:" in out and "Suggested shape:" in out
    spec = tmp_path / "td.json"
    assert cli_main(["export-openapi", "--out", str(spec)]) == 0
    capsys.readouterr()
    assert main([str(spec), "--json"], root=ROOT) == 0
    assert json.loads(capsys.readouterr().out)["spec"]["title"] == "TaskDesk"


def test_bad_input_exits_2(tmp_path, capsys):
    (tmp_path / "empty.json").write_text('{"openapi": "3.0.3", "paths": {}}')
    assert main([str(tmp_path / "empty.json")]) == 2
    assert main([str(tmp_path / "missing.json")]) == 2
    (tmp_path / "bad.json").write_text("{not json")
    assert main([str(tmp_path / "bad.json")]) == 2


def _op(path, method="get", **extra):
    return {path: {method: {"operationId": extra.pop("op", path.strip("/").replace("/", "_").replace("{", "").replace("}", "")),
                            "summary": "s", **extra}}}


def test_page_wrapper_counts_as_a_list():
    page = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object"}}, "next": {"type": "string"}}}
    spec = {"openapi": "3.0.3", "components": {"responses": {"Page": {"description": "ok", "content": {"application/json": {"schema": page}}}}},
            "paths": {**_op("/things", responses={"200": {"$ref": "#/components/responses/Page"}}),
                      **_op("/things/{id}", parameters=[{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                            responses={"200": {"description": "ok", "content": {"application/json": {"schema": {"type": "object"}}}}})}}
    titles = {x["title"] for x in find_risks(ops_from_spec(spec), 10, 1000, spec)}
    assert "ids the agent cannot list" not in titles


def test_openapi_31_type_lists():
    spec = {"openapi": "3.1.0", "paths": {**_op("/a/{id}", parameters=[{"name": "id", "in": "path", "required": True, "schema": {"type": ["integer", "null"]}}]),
                                          **_op("/b", "post", requestBody={"content": {"application/json": {"schema": {
                                              "type": "object", "properties": {"meta": {"type": ["object", "null"]}}}}}})}}
    titles = {x["title"] for x in find_risks(ops_from_spec(spec), 10, 1000, spec)}
    assert {"integer ids in the path", "nested objects or lists in the body"} <= titles


def test_odd_specs_fail_cleanly(tmp_path, capsys):
    cases = ['{"openapi": "3.1.0", "paths": {"/x": null}}', "[1]", '{"paths": {"/x": {"get": {"parameters": [{"in": "query"}]}}}}', "a: b",
             '{"openapi": "3.0.3"}']
    codes = []
    for i, text in enumerate(cases):
        f = tmp_path / f"s{i}.json"
        f.write_text(text)
        codes.append(main([str(f)], root=tmp_path))
    out = capsys.readouterr().out
    assert codes == [2, 2, 0, 2, 2] and "Traceback" not in out and "Convert YAML" in out


def test_ref_path_items_are_followed():
    spec = {"openapi": "3.0.3", "components": {"pathItems": {"P": {"get": {"operationId": "get_p", "summary": "s"}}}},
            "paths": {"/p": {"$ref": "#/components/pathItems/P"}}}
    assert [o.name for o in ops_from_spec(spec)] == ["get_p"]
