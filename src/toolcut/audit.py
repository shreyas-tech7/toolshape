"""`toolcut audit SPEC`: read any OpenAPI 3 spec and say what this repo's results suggest about its tools.

It prints the tool list size of the two shapes that can be generated from a spec (A, one tool per operation, and C,
search_api plus run_code), the spec features that drew failures in this repo's real runs, and a suggested shape.
Every risk names the taxonomy tag it comes from and that tag's count in results/taxonomy.json, and the suggestion
names the pass rates it rests on. Standard library only. The spec is read, never called.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from .openapi import SpecOp, SpecParam, ops_from_spec

DEFAULT_CONTEXT = 32768
BUDGET_SHARE = 0.25
MANY_OPTIONAL = 5
URL = "http://127.0.0.1:1"


def _bytes(tools: list[dict[str, Any]]) -> int:
    defs = [{"name": t["name"], "description": t.get("description", ""), "inputSchema": t["inputSchema"]} for t in tools]
    return len(json.dumps(defs, separators=(",", ":"), sort_keys=True).encode())


def sizes(ops: tuple[SpecOp, ...], label: str = "the") -> dict[str, dict[str, Any]]:
    from .report import est
    from .shapes.spec_shapes import SpecShapeA, SpecShapeC

    out: dict[str, dict[str, Any]] = {}
    for key, shape in (("A", SpecShapeA(URL, ops, label)), ("C", SpecShapeC(URL, ops, label, "api", "petstore"))):
        tools = shape.tools()
        n = _bytes(tools)
        out[key] = {"tools": len(tools), "bytes": n, "est_tokens": est(n)}
    return out


def _type(schema: Any) -> str:
    """The schema type, reading OpenAPI 3.1 type lists such as ["integer", "null"] as their non-null type."""
    t = schema.get("type") if isinstance(schema, dict) else None
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), None)
    return str(t or "")


def _id_param(op: SpecOp) -> SpecParam | None:
    return next((p for p in op.params if p.where == "path" and _type(p.schema) == "integer"), None)


def _list_paths(spec: dict[str, Any], ops: tuple[SpecOp, ...]) -> set[str]:
    """Paths of GET operations that return a list. Read from the 200 response schema when the spec gives one,
    otherwise every GET without a path parameter counts."""
    from .openapi import resolve

    typed, out = False, set()
    for path, item in (spec.get("paths") or {}).items():
        get = (item or {}).get("get")
        if not isinstance(get, dict):
            continue
        responses = get.get("responses") or {}
        resp = resolve(spec, responses.get("200") or responses.get("default") or {})
        content = (resp.get("content") or {}) if isinstance(resp, dict) else {}
        schema = resolve(spec, (content.get("application/json") or {}).get("schema"))
        if isinstance(schema, dict) and schema:
            typed = True
            props = schema.get("properties") or {}
            # A list, or a page wrapper such as {"items": [...], "next": ...}
            if _type(schema) == "array" or any(_type(v) == "array" for v in props.values() if isinstance(v, dict)):
                out.add(path)
    if not typed:
        out = {op.path for op in ops if op.method == "GET" and not any(p.where == "path" for p in op.params)}
    return out


def find_risks(ops: tuple[SpecOp, ...], tool_tokens: int, budget: int, spec: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Spec features tied to the failure tags of the real runs. Each risk: tag, title, operations, why."""
    risks = []
    lists = _list_paths(spec or {}, ops)
    no_list = []
    for op in ops:
        if op.method != "GET" or not op.path.endswith("}"):
            continue
        collection = op.path.rsplit("/", 1)[0]
        if not any(lp.startswith(collection + "/") or lp == collection for lp in lists):
            no_list.append(op.name)
    if no_list:
        risks.append({"tag": "bad arguments", "title": "ids the agent cannot list", "ops": no_list,
                      "why": "These read by id or name, but no operation lists them. Models guess and get not found."})
    ints = [op.name for op in ops if _id_param(op)]
    if ints:
        risks.append({"tag": "bad arguments", "title": "integer ids in the path", "ops": ints,
                      "why": "Models often send ids as strings. Accept both, or say the type in the description."})
    nested = sorted({op.name for op in ops for p in op.params if p.where == "body" and _type(p.schema) in ("object", "array")})
    if nested:
        risks.append({"tag": "invented field", "title": "nested objects or lists in the body", "ops": nested,
                      "why": "Models invent or drop keys inside nested values. Flatten them or give an example."})
    many = [op.name for op in ops if sum(not p.required for p in op.params) >= MANY_OPTIONAL]
    if many:
        risks.append({"tag": "invented field", "title": f"{MANY_OPTIONAL} or more optional arguments", "ops": many,
                      "why": "Long optional lists invite guessed names. Split the operation or drop rarely used arguments."})
    bare = [op.name for op in ops if not op.summary]
    if bare:
        risks.append({"tag": "wrong tool", "title": "operations with no summary", "ops": bare,
                      "why": "The model sees only the name. Add a one line summary."})
    if tool_tokens > budget:
        risks.append({"tag": "empty reply", "title": "shape A tool list over the budget", "ops": [],
                      "why": f"One tool per operation takes about {tool_tokens:,} tokens, over the {budget:,} token budget."})
    return risks


def evidence(root: Path) -> dict[str, Any]:
    """Counts and pass rates from this repo's committed results, or empty values when they are missing."""
    tags: Counter[str] = Counter()
    path = root / "results" / "taxonomy.json"
    if path.exists():
        try:
            tags = Counter(e["primary"] for e in json.loads(path.read_text())["episodes"])
        except (ValueError, KeyError, TypeError):
            tags = Counter()
    best: dict[str, float] = {}
    try:
        from .report import _model_eps, _pass_ci, record_run

        run = record_run(root)
    except (OSError, KeyError, ValueError):
        run = None
    if run:
        for _model, shapes in _model_eps(run).items():
            for shape, cell in shapes.items():
                if cell["done"]:
                    best[shape] = max(best.get(shape, 0.0), _pass_ci(cell["done"])[0])
    return {"tags": dict(tags), "best_pass": best, "run_ids": run["run_ids"] if run else []}


def suggest(size: dict[str, dict[str, Any]], budget: int, ev: dict[str, Any]) -> dict[str, str]:
    a_tokens = size["A"]["est_tokens"]
    best = ev["best_pass"]
    if a_tokens > budget:
        return {"shape": "C", "why": f"Shape A would take about {a_tokens:,} tokens of tool definitions, over the {budget:,} token budget. "
                + (f"Shape C passed at most {best.get('C', 0) * 100:.0f}% of tasks with this repo's small models, so use it with a model "
                   "that writes code well." if "C" in best else "Use it with a model that writes code well.")}
    if not best:
        return {"shape": "A", "why": "The tool list fits the budget. No real run is committed, so there is no pass rate to compare."}
    top = max(best, key=lambda k: best[k])
    rates = ", ".join(f"{k} {v * 100:.0f}%" for k, v in sorted(best.items()))
    if top in ("B", "D"):
        return {"shape": "A, then task tools", "why": f"The tool list fits the budget. In this repo's real runs the best pass rate per shape was "
                f"{rates}. Task tools (shape {top}) did best, so generate A to start and then write task sized tools for the common jobs."}
    return {"shape": top, "why": f"The tool list fits the budget. In this repo's real runs the best pass rate per shape was {rates}."}


def audit(spec: dict[str, Any], root: Path, context: int = DEFAULT_CONTEXT) -> dict[str, Any]:
    ops = ops_from_spec(spec)
    if not ops:
        raise ValueError("the spec has no operations under paths")
    budget = int(context * BUDGET_SHARE)
    size = sizes(ops, str((spec.get("info") or {}).get("title") or "the"))
    ev = evidence(root)
    risks = find_risks(ops, size["A"]["est_tokens"], budget, spec)
    for r in risks:
        r["seen"] = ev["tags"].get(r["tag"], 0)
    info = spec.get("info") or {}
    return {"spec": {"title": info.get("title", ""), "version": info.get("version", ""), "operations": len(ops)},
            "budget_tokens": budget, "sizes": size, "risks": risks, "suggestion": suggest(size, budget, ev), "evidence_runs": ev["run_ids"]}


def render(r: dict[str, Any]) -> str:
    s = r["spec"]
    lines = [f"{s['title']} {s['version']}: {s['operations']} operations", "", "Tool list size (compact JSON, about bytes / 4 tokens):"]
    for k, v in r["sizes"].items():
        lines.append(f"  shape {k}: {v['tools']} tools, {v['bytes']:,} bytes, about {v['est_tokens']:,} tokens")
    lines += ["", f"Likely failure risks (budget {r['budget_tokens']:,} tokens):"]
    if not r["risks"]:
        lines.append("  none found")
    src = " and ".join(r["evidence_runs"]) or "no committed run"
    for risk in r["risks"]:
        ops = ", ".join(risk["ops"][:6]) + (f" and {len(risk['ops']) - 6} more" if len(risk["ops"]) > 6 else "")
        lines.append(f"  [{risk['tag']}, {risk['seen']} failed episodes in {src}] {risk['title']}" + (f": {ops}" if ops else ""))
        lines.append(f"    {risk['why']}")
    lines += ["", f"Suggested shape: {r['suggestion']['shape']}", f"  {r['suggestion']['why']}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    ap = argparse.ArgumentParser(prog="toolcut audit", description=__doc__.splitlines()[0])
    ap.add_argument("spec", help="path to an OpenAPI 3 JSON file")
    ap.add_argument("--context", type=int, default=DEFAULT_CONTEXT, help="the model's context window in tokens")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    ap.add_argument("--results", default=None, help="folder that holds this repo's results/ (default: the current folder)")
    a = ap.parse_args(argv)
    try:
        text = Path(a.spec).read_text(encoding="utf-8")
    except OSError as e:
        print(f"toolcut audit: {e}")
        return 2
    try:
        spec = json.loads(text)
    except ValueError:
        print(f"toolcut audit: {a.spec} is not JSON. Only JSON specs are read. Convert YAML first, for example with yq -o=json.")
        return 2
    try:
        if not isinstance(spec, dict):
            raise ValueError("the top level of the spec must be an object")
        r = audit(spec, Path(a.results) if a.results else (root or Path.cwd()), a.context)
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        print(f"toolcut audit: cannot read this spec: {type(e).__name__}: {e}")
        return 2
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0
