"""Turn results files into markdown tables. The README and docs/REPORT.md use the same functions,
so every number in them comes from a results file written by a real run.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

from . import __version__
from .metrics import BOOT_N, BOOT_SEED, bootstrap_mean, paired_diff, wilson
from .tasks import TASKS

SHAPES = ("A", "B", "C", "D")
SHAPE_NAMES = {"A": "A: one tool per endpoint", "B": "B: task-sized tools", "C": "C: search_api + run_code",
               "D": "D: task tools, one job each"}


def tok(nbytes: float) -> float:
    return nbytes / 4


def load(path) -> dict:
    return json.loads(Path(path).read_text())


def _fmt(x: float, nd: int = 1) -> str:
    return f"{x:,.{nd}f}"


def _ci(m, lo, hi, nd=1) -> str:
    return f"{_fmt(m, nd)} [{_fmt(lo, nd)}, {_fmt(hi, nd)}]"


def _pct(k, n) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} [{lo * 100:.0f}%, {hi * 100:.0f}%]"


def by_shape(episodes: list[dict], agent: str) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    for e in episodes:
        if e["agent"] == agent:
            out[e["shape"]][e["task"]] = e
    return out


def sizes_table(sizes: dict) -> str:
    rows = ["| Shape | Tools | Definition bytes | Est. tokens |", "|---|---:|---:|---:|"]
    for k in SHAPES:
        s = sizes["shapes"][k]
        rows.append(f"| {SHAPE_NAMES[k]} | {s['tools']} | {s['bytes']:,} | {s['est_tokens']:,} |")
    m = sizes["meta"]
    rows.append("")
    rows.append(f"Source: `results/tool_sizes.json`, {m['date']}, read over {m['transport']}. Tokens are bytes / 4, rounded up. No model.")
    return "\n".join(rows)


def oracle_table(oracle: dict) -> str:
    eps = oracle["episodes"]
    orc = by_shape(eps, "oracle")
    rows = ["| Shape | Oracle passes [95% CI] | Wrong agents pass | Calls per task [95% CI] | Round-trip tokens per task [95% CI] | Seconds per task |",
            "|---|---|---|---|---|---:|"]
    for k in SHAPES:
        ts = [orc[k][t.id] for t in TASKS]
        wrong = [e for e in eps if e["shape"] == k and e["agent"] in ("noop", "swap")]
        calls = bootstrap_mean([e["tool_calls"] for e in ts])
        rt = bootstrap_mean([tok(e["arg_bytes"] + e["result_bytes"]) for e in ts])
        secs = sum(e["seconds"] for e in ts) / len(ts)
        rows.append(f"| {SHAPE_NAMES[k]} | {_pct(sum(e['passed'] for e in ts), len(ts))} | {sum(e['passed'] for e in wrong)}/{len(wrong)} "
                    f"| {_ci(*calls)} | {_ci(*rt, nd=0)} | {secs:.3f} |")
    m = oracle["meta"]
    rows.append("")
    rows.append(f"Source: `results/oracle.json`, {m['date']}, seed {m['seed']}, transport {m['transport']}, no model (scripted oracle). "
                f"Pass intervals are Wilson. The oracle is deterministic, so its intervals describe the spread over these {len(TASKS)} tasks, not run to run noise. Mean intervals are a bootstrap over the {len(TASKS)} tasks ({BOOT_N:,} resamples, seed {BOOT_SEED}). "
                "Seconds depend on the machine in `docs/ENVIRONMENT.md`.")
    return "\n".join(rows)


def _agent_eps(run: dict) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    for it in run["items"].values():
        if it["status"] == "done":
            e = it["episode"]
            out[e["shape"]][e["task"]] = e
    return out


SCRIPTED_NOTE = ("This is not a language model. A local fake endpoint replays the oracle's calls one per turn through the real agent loop, "
                 "so it shows the least an agent pays to make those calls.")


def cost_table(run: dict, source: str = "runs/scripted/state.json", note: str = SCRIPTED_NOTE) -> str:
    agent = _agent_eps(run)
    rows = ["| Shape | Passes [95% CI] | Model turns per task | Input tokens per task [95% CI] | Output tokens per task | Of which tool definitions |",
            "|---|---|---:|---|---:|---:|"]
    for k in SHAPES:
        ts = [agent[k][t.id] for t in TASKS if t.id in agent[k]]
        if not ts:
            continue
        inp = bootstrap_mean([e["extra"]["prompt_tokens"] for e in ts])
        out = sum(e["extra"]["completion_tokens"] for e in ts) / len(ts)
        turns = sum(e["extra"]["turns"] for e in ts) / len(ts)
        defs = sum(e["extra"]["tool_def_tokens"] for e in ts) / len(ts)
        rows.append(f"| {SHAPE_NAMES[k]} | {_pct(sum(e['passed'] for e in ts), len(ts))} | {turns:.1f} | {_ci(*inp, nd=0)} | {_fmt(out, 0)} | {_fmt(defs, 0)} |")
    m = run["meta"]
    src = {e["extra"].get("token_source") for s in agent.values() for e in s.values()}
    rows.append("")
    how = {"provider": "the usage field of each response", "estimate": "bytes / 4"}
    if m["provider"] == "local fake endpoint":
        how["provider"] = "the usage field of the local fake endpoint, which itself estimates bytes / 4"
    rows.append(f"Source: `{source}`, {m['created']}, model `{m['model']}` ({m['provider']}), transport {m['transport']}. "
                f"{note} Token counts come from {' and '.join(how[s] for s in sorted(src))}.")
    return "\n".join(rows)


def paired_table(oracle: dict, run: dict) -> str:
    orc = by_shape(oracle["episodes"], "oracle")
    agent = _agent_eps(run)
    ids = [t.id for t in TASKS]
    rows = ["| Comparison | Calls per task, difference [95% CI] | Input tokens per task, difference [95% CI] |", "|---|---|---|"]
    for k in SHAPES[1:]:
        dc = paired_diff([orc["A"][i]["tool_calls"] for i in ids], [orc[k][i]["tool_calls"] for i in ids])
        both = [i for i in ids if i in agent["A"] and i in agent[k]]
        dt = paired_diff([agent["A"][i]["extra"]["prompt_tokens"] for i in both], [agent[k][i]["extra"]["prompt_tokens"] for i in both])
        rows.append(f"| {k} minus A | {_ci(*dc, nd=2)} | {_ci(*dt, nd=0)} |")
    rows.append("")
    rows.append(f"Paired by task. The interval resamples the {len(ids)} task pairs. Calls come from the oracle run and tokens from the scripted agent run.")
    return "\n".join(rows)


def per_task_table(oracle: dict, run: dict) -> str:
    orc = by_shape(oracle["episodes"], "oracle")
    agent = _agent_eps(run)
    rows = ["| Task | Category | " + " | ".join(f"Calls {k}" for k in SHAPES) + " | " + " | ".join(f"Input tokens {k}" for k in SHAPES) + " |",
            "|---|---|" + "---:|" * (2 * len(SHAPES))]
    for t in TASKS:
        tk = [agent[k].get(t.id, {}).get("extra", {}).get("prompt_tokens") for k in SHAPES]
        rows.append(f"| {t.id} | {t.category} | " + " | ".join(str(orc[k][t.id]["tool_calls"]) for k in SHAPES) + " | "
                    + " | ".join(f"{x:,}" if x is not None else "n/a" for x in tk) + " |")
    return "\n".join(rows)


def category_wins(oracle: dict, run: dict) -> list[dict]:
    orc = by_shape(oracle["episodes"], "oracle")
    agent = _agent_eps(run)
    cats: dict[str, list[str]] = defaultdict(list)
    for t in TASKS:
        cats[t.category].append(t.id)
    out = []
    for cat, ids in cats.items():
        calls = {k: sum(orc[k][i]["tool_calls"] for i in ids) / len(ids) for k in SHAPES}
        toks = {}
        for k in SHAPES:
            have = [agent[k][i]["extra"]["prompt_tokens"] for i in ids if i in agent[k]]
            toks[k] = sum(have) / len(have) if len(have) == len(ids) else float("inf")
        out.append({"category": cat, "tasks": len(ids), "calls": calls, "tokens": toks,
                    "fewest_calls": min(SHAPES, key=lambda k: (calls[k], k)), "fewest_tokens": min(SHAPES, key=lambda k: (toks[k], k))})
    return out


CATEGORY_TEXT = {
    "single": "one change to one known record",
    "names": "the task names people or projects, not ids",
    "multi": "a few dependent steps",
    "bulk": "the same change to many records",
    "lookup": "a question answered by reading and counting",
}


def _n(x: float) -> str:
    return "n/a" if x == float("inf") else f"{x:,.0f}"


def wins_table(oracle: dict, run: dict) -> str:
    names = " / ".join(SHAPES)
    rows = [f"| Category | What it means | Tasks | Mean calls {names} | Mean input tokens {names} | Fewest tokens |", "|---|---|---:|---|---|---|"]
    for w in category_wins(oracle, run):
        c, t = w["calls"], w["tokens"]
        rows.append(f"| {w['category']} | {CATEGORY_TEXT.get(w['category'], '')} | {w['tasks']} | "
                    f"{' / '.join(f'{c[k]:.1f}' for k in SHAPES)} | {' / '.join(_n(t[k]) for k in SHAPES)} | {w['fewest_tokens']} |")
    rows.append("")
    rows.append("Computed from the oracle run and the scripted agent run. A real model adds wrong turns and retries that these numbers leave out.")
    return "\n".join(rows)


def _runs(root: Path) -> list[dict]:
    out = []
    for p in (root / "results" / "record").glob("*/status.json"):
        d = p.parent
        groups = [load(g) for g in sorted(d.glob("*/state.json"))]
        if groups:
            out.append({"run_id": d.name, "dir": d, "status": load(p), "groups": groups, "api": groups[0]["meta"].get("api", "taskdesk")})
    return out


def record_run(root: Path, api: str = "taskdesk") -> dict | None:
    """The committed real-model runs of one API, merged. Each (model, seed, shape) comes from the run with the most tasks
    for it, and among those the newest. So a pilot on a few tasks never hides a full run, and a later run that adds a
    shape (like shape D in full-2) joins the earlier one. Only runs that give at least one cell are listed."""
    runs = [r for r in _runs(root) if r["api"] == api]
    if not runs:
        return None
    best: dict[tuple, tuple] = {}
    for r in runs:
        for g in r["groups"]:
            m = g["meta"]
            by_shape: dict[str, dict] = defaultdict(dict)
            for key, it in g["items"].items():
                by_shape[key.split("|")[1]][key] = it
            for shape, items in by_shape.items():
                cell = (m["model"], m.get("seed"), shape)
                rank = (len({k.split("|")[0] for k in items}), r["status"]["finished"], r["run_id"])
                if cell not in best or rank > best[cell][0]:
                    best[cell] = (rank, r, m, items)
    used = sorted({v[1]["run_id"] for v in best.values()}, key=lambda i: next(r["status"]["finished"] for r in runs if r["run_id"] == i))
    groups: dict[tuple, dict] = {}
    for (model, seed, _shape), (_rank, _r, meta, items) in sorted(best.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]), kv[0][2])):
        g = groups.setdefault((model, seed), {"meta": meta, "items": {}})
        g["items"].update(items)
    chosen = [r for r in runs if r["run_id"] in used]
    status = {"finished": max(r["status"]["finished"] for r in chosen), "jobs": [j for r in chosen for j in r["status"]["jobs"]]}
    cells = {f"{model}|{seed}|{shape}": r["run_id"] for (model, seed, shape), (_rank, r, _m, _i) in best.items()}
    return {"run_id": used[-1], "run_ids": used, "dir": chosen[-1]["dir"], "status": status, "groups": list(groups.values()), "api": api,
            "cells": cells, "metas": [v[2] for _k, v in sorted(best.items(), key=lambda kv: str(kv[0]))]}


def _src(run: dict) -> str:
    ids = run.get("run_ids") or [run["run_id"]]
    return " and ".join(f"`results/record/{i}/`" for i in ids)


def _model_eps(run: dict) -> dict[str, dict[str, dict]]:
    """model tag -> shape -> {"done": [episodes], "planned": n}"""
    out: dict[str, dict[str, dict]] = defaultdict(lambda: defaultdict(lambda: {"done": [], "planned": 0}))
    for g in run["groups"]:
        for key, it in g["items"].items():
            cell = out[g["meta"]["model"]][key.split("|")[1]]
            cell["planned"] += 1
            if it["status"] == "done":
                cell["done"].append(it["episode"])
    return out


def _task_means(eps: list[dict], f) -> list[float]:
    """One value per task: the mean of f over that task's episodes. A task is the unit, not an episode, because repeats of a task
    with the same model are not independent."""
    by_task: dict[str, list[float]] = defaultdict(list)
    for e in eps:
        by_task[e["task"]].append(float(f(e)))
    return [sum(v) / len(v) for _, v in sorted(by_task.items())]


def _pass_ci(eps: list[dict]) -> tuple[float, float, float]:
    """Pass rate over tasks, each task scored by its pass rate across seeds, with a Wilson interval on the number of tasks."""
    rates = _task_means(eps, lambda e: e["passed"])
    lo, hi = wilson(sum(rates), len(rates))
    return sum(rates) / len(rates), lo, hi


def _digest(d: str) -> str:
    return d.removeprefix("sha256:")[:12]


def model_table(run: dict) -> str:
    cells = _model_eps(run)
    rows = ["| Model | Shape | Episodes | Pass rate [95% CI] | Tool calls per task [95% CI] | Input tokens per task [95% CI] | Output tokens per task | Seconds per task |",
            "|---|---|---:|---|---|---|---:|---:|"]
    for model in sorted(cells):
        for k in SHAPES:
            c = cells[model].get(k)
            if not c or not c["done"]:
                continue
            ts = c["done"]
            calls = bootstrap_mean(_task_means(ts, lambda e: e["tool_calls"]))
            inp = bootstrap_mean(_task_means(ts, lambda e: e["extra"]["prompt_tokens"]))
            out = sum(e["extra"]["completion_tokens"] for e in ts) / len(ts)
            rate, plo, phi = _pass_ci(ts)
            secs = sum(e["seconds"] for e in ts) / len(ts)
            n = f"{len(ts)}" if len(ts) == c["planned"] else f"{len(ts)} of {c['planned']}"
            rows.append(f"| {model} | {SHAPE_NAMES[k]} | {n} | {rate * 100:.0f}% [{plo * 100:.0f}%, {phi * 100:.0f}%] | {_ci(*calls)} | {_ci(*inp, nd=0)} "
                        f"| {_fmt(out, 0)} | {secs:.0f} |")
    metas = run.get("metas") or [g["meta"] for g in run["groups"]]
    models = sorted({(m["model"], m.get("model_digest", "")) for m in metas})
    seeds = sorted({m.get("seed") for m in metas if m.get("seed") is not None})

    def setting(key, default=None):
        vals = sorted({str(m.get(key) if m.get(key) is not None else default) for m in metas})
        return " and ".join(vals)
    src = {e["extra"].get("token_source") for m in cells.values() for c in m.values() for e in c["done"]}
    st = run["status"]
    unfinished = [j for j in st["jobs"] if j["result"] != "success" or j["failed"] or j["pending"]]
    seed_text = " and ".join(map(str, seeds)) if len(seeds) <= 2 else ", ".join(map(str, seeds))
    models_text = ", ".join(f"`{t}` (digest {_digest(d) or 'unknown'})" for t, d in models)
    tokens_text = ("the usage field of each Ollama response. Ollama keeps its prompt cache between the turns of an episode and after the first "
                   "turn counts only the tokens it had to read again, so these are tokens processed, not what an API that bills the full prompt "
                   "on every turn would charge" if src == {"provider"} else "the provider where given and bytes / 4 otherwise")
    rows.append("")
    rows.append(f"Source: {_src(run)}, finished {st['finished'][:10]}, lane {setting('provider')} over MCP stdio, "
                f"models {models_text}, seeds {seed_text}, temperature {setting('temperature')}, "
                f"context length {setting('num_ctx')}, at most {setting('max_tokens', 'unlimited')} tokens per reply. "
                f"The unit is the task: each task is scored by its pass rate across seeds. Pass intervals are Wilson over tasks. Mean intervals are a bootstrap over per-task means ({BOOT_N:,} resamples, seed {BOOT_SEED}). "
                f"Tokens come from {tokens_text}. "
                "Seconds are wall time per episode on a 4 CPU runner. These are small open models on a CPU, not frontier models. "
                "The numbers describe these models only and do not rank the shapes for other models.")
    if unfinished:
        rows.append("")
        rows.append(f"{len(unfinished)} of {len(st['jobs'])} jobs did not finish cleanly. See `status.json` in {_src(run)}.")
    return "\n".join(rows)


PAIRS = (("A", "B"), ("A", "C"), ("B", "C"), ("A", "D"), ("B", "D"))


def real_paired_table(run: dict) -> str:
    """Paired differences between shapes on the same tasks, per model. Each task is scored by its mean over seeds, and the bootstrap
    resamples tasks, so a pair is (task, model) seen in both shapes."""
    cells = _model_eps(run)
    rows = ["| Model | Comparison | Tasks | Pass rate difference [95% CI] | Tool calls difference [95% CI] | Input tokens difference [95% CI] |",
            "|---|---|---:|---|---|---|"]
    for model in sorted(cells):
        for x, y in PAIRS:
            ex, ey = cells[model].get(x, {}).get("done", []), cells[model].get(y, {}).get("done", [])
            common = sorted({e["task"] for e in ex} & {e["task"] for e in ey})
            if not common:
                continue
            fx = [e for e in ex if e["task"] in common]
            fy = [e for e in ey if e["task"] in common]
            diffs = []
            for f, nd, scale in ((lambda e: e["passed"], 0, 100), (lambda e: e["tool_calls"], 1, 1), (lambda e: e["extra"]["prompt_tokens"], 0, 1)):
                m, lo, hi = paired_diff(_task_means(fx, f), _task_means(fy, f))
                diffs.append(_ci(m * scale, lo * scale, hi * scale, nd) + (" pts" if scale == 100 else ""))
            rows.append(f"| {model} | {y} minus {x} | {len(common)} | " + " | ".join(diffs) + " |")
    rows.append("")
    rows.append(f"Source: {_src(run)}. Each row subtracts the first shape from the second on the same tasks with the same model. "
                f"A task's value is its mean over seeds. The interval is a paired bootstrap over tasks ({BOOT_N:,} resamples, seed {BOOT_SEED}). "
                "An interval that excludes 0 is a difference these runs can see. One that includes 0 is not.")
    return "\n".join(rows)


def taxonomy_table(root: Path) -> str:
    from .taxonomy import table

    path = root / "results" / "taxonomy.json"
    if not path.exists():
        return "No taxonomy yet. Run `python -m toolcut.taxonomy`."
    data = load(path)
    ids = data.get("run_ids") or [data["run_id"]]
    runs = ("run " if len(ids) == 1 else "runs ") + " and ".join(f"`{i}`" for i in ids)
    return (table(data) + "\n\n" + f"Source: `results/taxonomy.json`, every failed episode of {runs} (the episodes in the model table above), "
            "replayed offline and tagged by the rules in "
            "`src/toolcut/taxonomy.py`. Each episode gets one primary tag, the first that applies in the order of the table. "
            "The rules read the transcript only, never the model's own account of what it did.")


def _show(msg: dict, limit: int = 240) -> list[str]:
    def cut(t: str) -> str:
        t = " ".join(str(t).split())
        return t if len(t) <= limit else t[:limit] + " ..."

    if msg["role"] == "tool":
        return ["tool:  " + cut(msg.get("content", ""))]
    out = []
    if (msg.get("content") or "").strip():
        out.append("model: " + cut(msg["content"]))
    for c in msg.get("tool_calls") or []:
        fn = c.get("function") or {}
        out.append(f"call:  {fn.get('name')} {cut(fn.get('arguments') or '')}")
    if not out:
        out.append("model: (empty reply)")
    return out


def taxonomy_examples(root: Path) -> str:
    """Three example transcripts: for each shape, the first episode of three or more lines with that shape's most common primary tag
    among such episodes."""
    import gzip
    from collections import Counter

    path = root / "results" / "taxonomy.json.gz"
    if not path.exists():
        return ""
    data = json.loads(gzip.decompress(path.read_bytes()))
    parts = []
    for k in SHAPES:
        rows = sorted((r for r in data["episodes"] if r["shape"] == k and len([ln for m in r["transcript"][2:] for ln in _show(m)]) >= 3),
                      key=lambda r: (r["run"], r["task"]))
        if not rows:
            continue
        top = Counter(r["primary"] for r in rows).most_common(1)[0][0]
        r = next(r for r in rows if r["primary"] == top)
        body = [ln for m in r["transcript"][2:] for ln in _show(m)][:14]
        parts.append(f"**Shape {k}, {top}** (`{r['model']}`, seed {r['seed']}, task {r['task']}). Tags: {', '.join(r['tags'])}. "
                     f"Scorer: {r['reasons'][0] if r['reasons'] else 'no reason given'}.\n\n```text\n" + "\n".join(body) + "\n```")
    return "\n\n".join(parts)


def _pct_change(before: float, after: float) -> float:
    return (after / before - 1) * 100


def _change(p: float, less: str = "less", more: str = "more") -> str:
    nd = 2 if abs(p) >= 99.5 else 1
    return f"{abs(p):.{nd}f}% {less if p < 0 else more}"


def _shape_means(run: dict | None) -> dict[str, dict[str, dict]]:
    """model -> shape -> {"input": mean per task input tokens, "pass": pass rate over tasks}, for shapes A and C."""
    out: dict[str, dict[str, dict]] = {}
    if not run:
        return out
    for model, shapes in sorted(_model_eps(run).items()):
        a, c = shapes.get("A", {}).get("done", []), shapes.get("C", {}).get("done", [])
        common = {e["task"] for e in a} & {e["task"] for e in c}
        if not common:
            continue
        out[model] = {}
        for k, eps in (("A", a), ("C", c)):
            eps = [e for e in eps if e["task"] in common]
            inp = _task_means(eps, lambda e: e["extra"]["prompt_tokens"])
            out[model][k] = {"input": sum(inp) / len(inp), "pass": _pass_ci(eps)[0], "tasks": len(common)}
    return out


def outside_check(root: Path) -> str:
    """Shape C against shape A here, next to public claims for the same design elsewhere. Their numbers come from
    results/outside_check.json, ours from results/tool_sizes.json and the committed real run."""
    path = root / "results" / "outside_check.json"
    if not path.exists():
        return "No outside check yet."
    ref = load(path)
    sizes = load(root / "results" / "tool_sizes.json")["shapes"]
    run = record_run(root)
    means = _shape_means(run)
    rows = ["| Reference | Published | Kind | What was counted | One tool per endpoint or plain MCP | Code execution design | Change |",
            "|---|---|---|---|---:|---:|---|"]
    theirs = {}
    for r in ref["references"]:
        theirs[r["id"]] = _pct_change(r["before"], r["after"])
        rows.append(f"| [{r['who']}: {r['title']}]({r['url']}) | {r['published']} | {r['kind']} | {r['measure']} | {r['before']:,} | {r['after']:,} "
                    f"| {_change(theirs[r['id']])} |")
    rows += ["", "| This repo | Model | Shape A | Shape C | Change | Pass rate A | Pass rate C |", "|---|---|---:|---:|---|---:|---:|"]
    tool = _pct_change(sizes["A"]["bytes"], sizes["C"]["bytes"])
    rows.append(f"| tool list bytes (`results/tool_sizes.json`) | none | {sizes['A']['bytes']:,} | {sizes['C']['bytes']:,} | {_change(tool)} | n/a | n/a |")
    for model, m in means.items():
        ch = _pct_change(m["A"]["input"], m["C"]["input"])
        rows.append(f"| input tokens per task ({m['A']['tasks']} tasks) | {model} | {m['A']['input']:,.0f} | {m['C']['input']:,.0f} | {_change(ch)} "
                    f"| {m['A']['pass'] * 100:.0f}% | {m['C']['pass'] * 100:.0f}% |")
    from .taskdesk.ops import OPS

    cf = next((r for r in ref["references"] if r["ours"] == "tool_list"), None)
    lines = ["", f"Their numbers come from `results/outside_check.json`, read on {ref['meta']['read']}. Ours come from `results/tool_sizes.json`"
             + (f" and {_src(run)}." if run else ".")]
    lines += [""] + [f"- {r['who']}: {r['setting']}" for r in ref["references"]]
    if cf:
        lines.append("")
        lines.append(f"**Tool list.** Shape C's tool list is {_change(tool, 'smaller', 'larger')} than shape A's here, against "
                     f"{_change(theirs[cf['id']], 'smaller', 'larger')} for {cf['who']}. The direction matches and the size does not. "
                     "The reason is scale. Shape C costs about the same at any API size, because it has two tools whatever the API holds. "
                     f"Shape A grows with every endpoint. TaskDesk has {len(OPS)} endpoints. The {cf['who']} API has over {cf['endpoints']:,}, "
                     "so the same design saves a far larger share there.")
    measured = [r for r in ref["references"] if r["ours"] == "real_input"]
    if means and measured:
        changes = {model: _pct_change(m["A"]["input"], m["C"]["input"]) for model, m in means.items()}
        fewer = [model for model, ch in changes.items() if ch < 0]
        unclear = []
        for model in means:
            eps = _model_eps(run)[model]
            a, c = eps["A"]["done"], eps["C"]["done"]
            common = {e["task"] for e in a} & {e["task"] for e in c}
            _m, lo, hi = paired_diff(_task_means([e for e in a if e["task"] in common], lambda e: e["extra"]["prompt_tokens"]),
                                     _task_means([e for e in c if e["task"] in common], lambda e: e["extra"]["prompt_tokens"]))
            if lo <= 0 <= hi:
                unclear.append(model)
        best_c = max(m["C"]["pass"] for m in means.values())
        named = " and ".join(f"{r['who']} {_change(theirs[r['id']])}" for r in measured)
        least_outside = min(abs(theirs[r["id"]]) for r in measured)
        size_word = ("smaller for every model" if all(-v < least_outside for v in changes.values())
                     else "as large or larger for " + ", ".join(f"`{k}`" for k, v in changes.items() if -v >= least_outside))
        how_many = "every model" if len(fewer) == len(changes) else "most models" if 2 * len(fewer) > len(changes) else "fewer than half the models"
        early = ""
        tax = root / "results" / "taxonomy.json"
        tax_data = load(tax) if tax.exists() else None
        if tax_data and tax_data.get("run_ids", [tax_data["run_id"]]) == run["run_ids"]:
            failed_c = [e for e in tax_data["episodes"] if e["shape"] == "C"]
            quit_c = [e for e in failed_c if e["primary"] in ("empty reply", "call as text", "gave up")]
            if failed_c:
                early = (f" {len(quit_c)} of {len(failed_c)} failed shape C episodes ended with an empty reply, a call written as text "
                         "or giving up (see the failure taxonomy).")
        lines.append("")
        lines.append(f"**Input tokens per task.** Shape C used fewer input tokens than shape A for {len(fewer)} of {len(changes)} models here "
                     f"({', '.join(f'`{k}` {_change(v)}' for k, v in changes.items())}), against {named}. "
                     f"The direction matches for {how_many} and the size is {size_word}."
                     + (f" For {', '.join(f'`{k}`' for k in unclear)} the paired interval of the difference includes 0, so these runs cannot tell the "
                        "two shapes apart on input tokens." if unclear else "")
                     + f" One likely reason for the gap is that shape C passed at most {best_c * 100:.0f}% of tasks here, while the measured outside "
                     "run passed every run with both designs. These small CPU models seldom write working code against `search_api`." + early
                     + " So part of the saving here is the cost of stopping early, not of doing the same work more cheaply."
                     + " The counts also differ in kind. Ollama reuses its prompt cache after the first turn of an episode and counts only new "
                     "tokens, so the tool list is counted about once per episode here, while a count of full prompts pays it on every request. "
                     "That makes shape A look cheaper here than per request billing would."
                     + (" A model that keeps going in shape C resends the whole history each turn, which is how "
                        + ", ".join(f"`{k}`" for k, v in changes.items() if v > 0) + " paid more on average." if len(fewer) < len(changes) else "")
                     + " The Anthropic figure is one example workflow with no measured baseline, so it shows a direction, not a size to match.")
    return "\n".join(rows + lines)


def _paired_cell(run: dict, model: str, x: str, y: str, f, scale: float = 1.0) -> tuple[float, float, float, int] | None:
    """y minus x for one model on the tasks both shapes ran, with the paired bootstrap interval, times scale."""
    cells = _model_eps(run)[model]
    ex, ey = cells.get(x, {}).get("done", []), cells.get(y, {}).get("done", [])
    common = {e["task"] for e in ex} & {e["task"] for e in ey}
    if not common:
        return None
    m, lo, hi = paired_diff(_task_means([e for e in ex if e["task"] in common], f), _task_means([e for e in ey if e["task"] in common], f))
    return m * scale, lo * scale, hi * scale, len(common)


def _pts(c) -> str:
    return f"{c[0]:+.0f} points [{c[1]:+.0f}, {c[2]:+.0f}]"


def rules_page(root: Path) -> str:
    """Tool design rules, each with the numbers from this repo that back it. Built only from results files."""
    run = record_run(root)
    if not run:
        return "No real-model run yet, so no rule has evidence."
    models = sorted(_model_eps(run))
    pet = record_run(root, "petstore")
    passed = lambda e: e["passed"]  # noqa: E731
    sizes = load(root / "results" / "tool_sizes.json")["shapes"]
    tax_path = root / "results" / "taxonomy.json"
    tax = load(tax_path) if tax_path.exists() else {"episodes": []}
    tags = defaultdict(lambda: defaultdict(int))
    for e in tax["episodes"]:
        tags[e["primary"]][e["shape"]] += 1
    shapes_present = [k for k in SHAPES if any(_model_eps(run)[m].get(k, {}).get("done") for m in models)]
    out = [f"Every number below comes from {_src(run)}, `results/tool_sizes.json` or `results/taxonomy.json`, and is rewritten by "
           "`toolcut readme`. Differences are paired over the same tasks with the same model, with a 95% bootstrap interval over tasks "
           f"({BOOT_N:,} resamples). These are small open models on a CPU. The rules are what held for them, not laws for every model. "
           "Shape D was designed from the failures of the first run on the same tasks, so every rule that leans on shape D is measured in "
           "sample. A new task set or a second API would test it out of sample.", ""]

    def per_model(x, y, run=run):
        parts, clear, unclear = [], [], []
        for m in sorted(_model_eps(run)):
            c = _paired_cell(run, m, x, y, passed, 100)
            if c:
                parts.append(f"`{m}` {_pts(c)}")
                (unclear if c[1] <= 0 <= c[2] else clear).append(f"`{m}`")
        text = ", ".join(parts) + "."
        if unclear and clear:
            text += f" The interval excludes 0 for {' and '.join(clear)}. For {' and '.join(unclear)} these runs cannot tell the shapes apart."
        elif unclear:
            text += " Every interval includes 0, so these runs cannot tell the shapes apart."
        return text

    rules = []
    if "D" in shapes_present:
        rules.append(("Shape tools around the jobs people do, not around the endpoints.",
                      f"Task tools with one job each (shape D) against one tool per endpoint (shape A), pass rate: {per_model('A', 'D')}"))
        rules.append(("Prefer one job per tool to an action argument, with errors that name the valid arguments.",
                      f"Shape D splits each action of shape B into its own tool, and also accepts loose types and lists valid arguments in its "
                      f"errors, so this measures the bundle, not one change. Pass rate, D minus B: {per_model('B', 'D')}"))
    elif "B" in shapes_present:
        rules.append(("Shape tools around the jobs people do, not around the endpoints.",
                      f"Task tools (shape B) against one tool per endpoint (shape A), pass rate: {per_model('A', 'B')}"))
    if "C" in shapes_present:
        a, c = sizes["A"]["bytes"], sizes["C"]["bytes"]
        best_c = max(_pass_ci(_model_eps(run)[m]["C"]["done"])[0] for m in models if _model_eps(run)[m].get("C", {}).get("done"))
        rules.append(("A smaller tool list is not the goal on its own. Small models fail when they must write code to use the API.",
                      f"Shape C's tool list is {(1 - c / a) * 100:.0f}% smaller than shape A's ({c:,} against {a:,} bytes), yet its best pass "
                      f"rate on TaskDesk with any model was {best_c * 100:.0f}%. Pass rate on TaskDesk, C minus A: {per_model('A', 'C')} Of the failed shape C episodes, "
                      f"{tags['empty reply']['C']} ended with an empty reply, {tags['call as text']['C']} with a call written as text and "
                      f"{tags['bad code']['C']} with code that crashed."
                      + (f" On the second API (Petstore, {_src(pet)}), which no shape was designed from, C minus A: {per_model('A', 'C', pet)}"
                         if pet and any(_model_eps(pet)[m].get("C", {}).get("done") for m in _model_eps(pet)) else "")))
    failed_by_shape = {k: sum(tags[t][k] for t in tags) for k in shapes_present}

    def share(tag):
        return ", ".join(f"{k} {tags[tag][k]} of {failed_by_shape[k]}" for k in shapes_present)

    if tags["invented field"]:
        counts = share("invented field")
        rules.append(("When a call has a wrong argument, say which arguments the tool takes.",
                      f"Failed episodes whose first problem was an invented argument or field, of all failed episodes per shape: {counts}. Shape D's errors list the "
                      "valid arguments and it accepts ids sent as strings and lists sent as JSON text."))
    if tags["bad arguments"]:
        counts = share("bad arguments")
        top = [k for k in shapes_present if tags["bad arguments"][k] and tags["bad arguments"][k] == max(tags[t][k] for t in tags)]
        rules.append(("Expect wrong values even when the argument names are right.",
                      f"Failed episodes whose first problem was a refused value (wrong type, missing, not found), of all failed episodes per shape: {counts}. "
                      + (f"It was the most common first failure in shape{'s' if len(top) > 1 else ''} {', '.join(top)}. " if top else "")
                      + "Shape D's error text and looser types removed invented arguments, and its not found errors name the tool that lists "
                      "real ids, but guessed values remained."))
    scripted_path = root / "runs" / "scripted" / "state.json"
    if scripted_path.exists():
        agent = _agent_eps(load(scripted_path))
        if agent.get("A"):
            eps = list(agent["A"].values())
            inp = sum(e["extra"]["prompt_tokens"] for e in eps) / len(eps)
            defs = sum(e["extra"]["tool_def_tokens"] for e in eps) / len(eps)
            rules.append(("Count the tool list as a cost paid on every request.",
                          f"Shape A's tool list is about {sizes['A']['est_tokens']:,} tokens (bytes / 4) and shape C's about {sizes['C']['est_tokens']:,}. "
                          f"An API that bills the full prompt pays it on every turn. In the scripted run (`runs/scripted/state.json`, the oracle's calls "
                          f"one per turn, counted as bytes / 4), tool definitions were {defs:,.0f} of {inp:,.0f} input tokens per task in shape A. "
                          "Ollama's own counts in the real runs reuse a cache after the first turn, so they hide most of this repeat cost."))
    for i, (rule, why) in enumerate(rules, 1):
        out += [f"## {i}. {rule}", "", why, ""]
    return "\n".join(out).rstrip("\n")


def petstore_status(root: Path) -> str:
    run = record_run(root, "petstore")
    if not run:
        return "No real-model run on Petstore is committed yet. `record/request.json` asks for one."
    return model_table(run) + "\n\n" + real_paired_table(run)


def model_status(root: Path) -> str:
    run = record_run(root)
    if run:
        return model_table(run)
    state = root / "runs" / "model" / "state.json"
    if state.exists():
        return cost_table(load(state), source=str(state.relative_to(root)), note="A real model, recorded with `toolcut record`.")
    return ("No run with a real model yet. The build machine had no provider key and could not reach api.groq.com or openrouter.ai "
            "(see `docs/build/v1/BLOCKERS.md`). `docs/HUMAN_STEPS.md` gives the two commands that record one.")


def real_headline(run: dict) -> str:
    parts = []
    for model, shapes in sorted(_model_eps(run).items()):
        per = []
        for k in SHAPES:
            done = shapes.get(k, {}).get("done", [])
            if done:
                rate, lo, hi = _pass_ci(done)
                per.append(f"{k} {rate * 100:.0f}% [{lo * 100:.0f}%, {hi * 100:.0f}%]")
        parts.append(f"`{model}` passes " + ", ".join(per))
    return "Real open models ran over MCP in GitHub Actions on " + run["status"]["finished"][:10] + ". " + " ".join(p + "." for p in parts)


def status_line(sizes: dict, oracle: dict, run: dict | None = None) -> str:
    orc = [e for e in oracle["episodes"] if e["agent"] == "oracle"]
    wrong = [e for e in oracle["episodes"] if e["agent"] != "oracle"]
    n = oracle["meta"]["tasks"]
    per = {k: sum(e["passed"] for e in orc if e["shape"] == k) for k in SHAPES}
    solved = f"{per['A']} of {n} tasks in every shape" if len(set(per.values())) == 1 else ", ".join(f"{v} of {n} in {k}" for k, v in per.items())
    a, c = sizes["shapes"]["A"]["bytes"], sizes["shapes"]["C"]["bytes"]
    version = __version__.replace("rc", "-rc")
    scripted = f"The oracle solves {solved} and the wrong agents solve {sum(e['passed'] for e in wrong)} of {len(wrong)}. "
    head = f"{real_headline(run)} The scripted {scripted[4:]}" if run else scripted
    kind = "a release candidate" if "rc" in __version__ else "tool shapes compared on two APIs"
    return (f"**Status:** v{version}, {kind}. {head}Shape C's tool list is {c:,} bytes against {a:,} for shape A. "
            + ("" if run else "No real model has run yet, so the model results are blocked (see Limits)."))


def facts_line(sizes: dict) -> str:
    from .taskdesk.ops import OPS

    cats = sorted({t.category for t in TASKS})
    t = {k: sizes["shapes"][k]["tools"] for k in SHAPES}
    return (f"TaskDesk has {len(OPS)} endpoints. The benchmark has {len(TASKS)} tasks in {len(cats)} categories "
            f"({', '.join(cats)}). Shape A has {t['A']} tools, shape B has {t['B']} and shape C has {t['C']}.")


def sections(root: Path) -> dict[str, str]:
    res = root / "results"
    sizes = load(res / "tool_sizes.json")
    oracle = load(res / "oracle.json")
    run = load(root / "runs" / "scripted" / "state.json")
    return {
        "status": status_line(sizes, oracle, record_run(root)),
        "facts": facts_line(sizes),
        "sizes": sizes_table(sizes),
        "results": oracle_table(oracle),
        "cost": cost_table(run),
        "paired": paired_table(oracle, run),
        "wins": wins_table(oracle, run),
        "per_task": per_task_table(oracle, run),
        "model": model_status(root),
        "real_paired": real_paired_table(record_run(root)) if record_run(root) else "No real-model run yet.",
        "taxonomy": taxonomy_table(root),
        "petstore": petstore_status(root),
        "outside": outside_check(root),
        "rules": rules_page(root),
    }


def full_report(root: Path) -> str:
    s = sections(root)
    parts = [
        "# toolcut report", "",
        "Generated by `toolcut report`. Do not edit by hand.", "",
        "## Tool definition sizes", "", s["sizes"], "",
        "## Oracle and wrong agents over MCP", "", s["results"], "",
        "## Cost per task through the agent loop", "", s["cost"], "",
        "## Paired differences against shape A", "", s["paired"], "",
        "## When each shape wins", "", s["wins"], "",
        "## Real model run", "", s["model"], "",
        "## Paired shape comparisons from the real run", "", s["real_paired"], "",
        "## Failure taxonomy", "", s["taxonomy"], "",
        "### Three example transcripts", "", taxonomy_examples(root), "",
        "## Second API: Swagger Petstore", "", s["petstore"], "",
        "## Outside check", "", s["outside"], "",
        "## Per task", "", s["per_task"], "",
    ]
    return "\n".join(parts)


START = "<!-- toolcut:{}:start -->"
END = "<!-- toolcut:{}:end -->"


def fill(text: str, secs: dict[str, str]) -> str:
    for name, body in secs.items():
        a, b = START.format(name), END.format(name)
        if a not in text:
            continue
        head, rest = text.split(a, 1)
        _old, tail = rest.split(b, 1)
        text = f"{head}{a}\n{body}\n{b}{tail}"
    return text


def stale(text: str, secs: dict[str, str]) -> list[str]:
    """Names of sections whose README text differs from what the results files give."""
    out = []
    for name, body in secs.items():
        a, b = START.format(name), END.format(name)
        if a in text:
            cur = text.split(a, 1)[1].split(b, 1)[0].strip("\n")
            if cur != body:
                out.append(name)
    return out


def est(nbytes: int) -> int:
    """Tokens for a byte count, the same estimate the agent uses."""
    return math.ceil(nbytes / 4)


__all__ = ["est", "fill", "full_report", "sections", "stale"]
