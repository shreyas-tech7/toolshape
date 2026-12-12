"""Write docs/cli.md, the CLI reference, from the toolcut argument parser.

    .venv/bin/python scripts/make_cli_reference.py          # write docs/cli.md
    .venv/bin/python scripts/make_cli_reference.py --check  # exit 1 if docs/cli.md is stale
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/cli.md"


def _sentence(text: str) -> str:
    return text[:1].upper() + text[1:] + "."


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _options(sp: argparse.ArgumentParser) -> list[str]:
    rows = ["| Option | Default | What it does |", "| --- | --- | --- |"]
    for act in sp._actions:
        if isinstance(act, argparse._HelpAction):
            continue
        name = ", ".join(act.option_strings) or act.dest
        if act.choices and not isinstance(act, argparse._SubParsersAction):
            name += " {" + ",".join(map(str, act.choices)) + "}"
        elif act.nargs != 0 and act.option_strings:
            name += " " + (act.metavar or act.dest.upper())
        default = "" if act.default in (None, False, argparse.SUPPRESS) else f"`{act.default}`"
        need = "required. " if act.required and act.option_strings else ""
        rows.append(f"| `{_cell(name)}` | {_cell(default)} | {need}{_cell(act.help or '')} |")
    return rows


def render() -> str:
    """Built from the parser's actions, not format_help(), so the page is the same on every Python version."""
    from toolcut.cli import build_parser

    p = build_parser()
    sub = next(a for a in p._actions if isinstance(a, argparse._SubParsersAction))
    helps = {c.dest: c.help for c in sub._choices_actions}
    out = ["# CLI reference", "", "Written by `scripts/make_cli_reference.py` from the argument parser. Do not edit by hand.", "",
           p.description or "", "", "| Command | What it does |", "| --- | --- |"]
    out += [f"| [`toolcut {n}`](#toolcut-{n}) | {_cell(helps.get(n) or '')} |" for n in sub.choices]
    out.append("")
    for name, sp in sub.choices.items():
        out += [f"## toolcut {name}", "", _sentence(helps.get(name) or ""), ""]
        out += _options(sp) if len(sp._actions) > 1 else ["No options."]
        out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    text = render()
    if a.check:
        if not OUT.exists() or OUT.read_text() != text:
            print("docs/cli.md is stale. Run scripts/make_cli_reference.py.")
            return 1
        print("docs/cli.md matches the parser")
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
