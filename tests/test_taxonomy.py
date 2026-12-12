"""The failure taxonomy: rules on small hand-made transcripts, and the committed file covers every failed real episode."""

import json
from pathlib import Path

from toolcut.taxonomy import ORDER, table, tag

ROOT = Path(__file__).resolve().parent.parent
NAMES = {"add_comment", "get_user", "run_code", "search_api"}


def call(i, name, args):
    return {"role": "assistant", "content": "", "tool_calls": [{"id": f"c{i}", "function": {"name": name, "arguments": json.dumps(args)}}]}


def result(i, text):
    return {"role": "tool", "tool_call_id": f"c{i}", "content": text}


def ep(stop="done", tokens=10):
    return {"extra": {"stop": stop, "completion_tokens": tokens}}


START = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]


def test_each_rule_fires_on_its_own_case():
    assert tag(START + [call(1, "get_user", {"user_id": 1}), result(1, '{"id":1}'), {"role": "assistant", "content": "Done."}], ep(), NAMES) == ["wrong end state"]
    assert tag(START + [call(1, "nope", {}), result(1, 'ERROR: {"error":"unknown tool nope"}'), {"role": "assistant", "content": "x"}], ep(), NAMES)[0] == "wrong tool"
    bad = START + [call(1, "add_comment", {"task_id": "a"}), result(1, 'ERROR: {"error": "task_id must be an integer", "status": 400}'),
                   {"role": "assistant", "content": "I could not."}]
    assert tag(bad, ep(), NAMES) == ["bad arguments", "gave up"]
    inv = START + [call(1, "add_comment", {"x": 1}), result(1, 'ERROR: {"error": "add_comment() got unexpected argument(s): x"}'),
                   {"role": "assistant", "content": "no"}]
    assert tag(inv, ep(), NAMES)[0] == "invented field"
    code = START + [call(1, "run_code", {"code": "x("}), result(1, "ERROR: Error: SyntaxError: bad (script line 1)"), {"role": "assistant", "content": "no"}]
    assert tag(code, ep(), NAMES)[0] == "bad code"


def test_loop_text_call_empty_reply_and_gave_up():
    same = [m for i in range(3) for m in (call(i, "get_user", {"user_id": 1}), result(i, '{"id":1}'))]
    assert tag(START + same + [{"role": "assistant", "content": "ok"}], ep(), NAMES)[0] == "loop"
    assert tag(START + [{"role": "assistant", "content": "ok"}], ep(stop="max_turns"), NAMES)[0] == "loop"
    text = START + [{"role": "assistant", "content": '{"name":"taskdesk.delete_task","parameters":{"task_id": "59"}}'}]
    assert tag(text, ep(), NAMES) == ["call as text"]
    assert tag(START + [{"role": "assistant", "content": ""}], ep(tokens=31), NAMES) == ["empty reply"]
    assert tag(START + [{"role": "assistant", "content": "None of the tools can do that."}], ep(), NAMES) == ["gave up"]


def test_committed_taxonomy_covers_every_failed_episode_of_the_model_table():
    """The taxonomy tags exactly the failed episodes the README's merged model table counts, no more and no fewer."""
    from toolcut.report import record_run

    data = json.loads((ROOT / "results" / "taxonomy.json").read_text())
    merged = record_run(ROOT)
    assert data["run_ids"] == merged["run_ids"]
    failed = set()
    for run_id in data["run_ids"]:
        for state in (ROOT / "results" / "record" / run_id).glob("*/state.json"):
            s = json.loads(state.read_text())
            for key, item in s["items"].items():
                shape = key.split("|")[1]
                if merged["cells"][f"{s['meta']['model']}|{s['meta'].get('seed')}|{shape}"] == run_id and not item["episode"]["passed"]:
                    failed.add((state.parent.name, *key.split("|")[:2]))
    tagged = [(r["run"], r["task"], r["shape"]) for r in data["episodes"]]
    assert len(tagged) == len(set(tagged)) and set(tagged) == failed
    assert all(r["primary"] == r["tags"][0] and r["primary"] in ORDER for r in data["episodes"])
    assert (ROOT / "results" / "taxonomy.json.gz").is_file()
    assert "| failed episodes |" in table(data)
