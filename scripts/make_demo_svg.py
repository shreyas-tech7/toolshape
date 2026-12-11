"""Write docs/demo.svg: an animated terminal recording of a real replay run.

It runs `toolcut replay` on one task of the committed qwen2.5:7b record runs (shapes A, B and C from full-1,
shape D from full-2), then `toolcut readme --check`, and draws the session as an SVG that plays in a loop.
Everything runs offline from the committed fixtures. The output depends only on those files, so
`--check` can confirm the committed SVG is current.

    .venv/bin/python scripts/make_demo_svg.py          # write docs/demo.svg
    .venv/bin/python scripts/make_demo_svg.py --check  # exit 1 if docs/demo.svg is stale
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/demo.svg"
TOOLCUT = str(Path(sys.executable).parent / "toolcut")
TASK = "t09"
RUNS = [
    ("results/record/full-1/qwen2.5-7b-s1", "replay-abc"),
    ("results/record/full-2/qwen2.5-7b-s1", "replay-d"),
]

FONT, LINE, PAD, CHAR = 14, 20, 16, 8.43
TYPE_S, OUT_S, CMD_PAUSE, END_S = 0.03, 0.35, 0.6, 4.0


def session(tmp: Path) -> list[tuple[str, str]]:
    """(kind, text) lines of the session, kind is 'note', 'cmd' or 'out'."""
    from toolcut.tasks import TASKS_BY_ID

    lines = [("note", f"# Task {TASK}: {TASKS_BY_ID[TASK].prompt} Model qwen2.5:7b, recorded in GitHub Actions."),
             ("note", "# Replayed offline from the committed fixtures. No model, no key, no network.")]
    cmds = [["replay", "--run-dir", run, "--out", f"out/demo/{name}", "--tasks", TASK, "--show"] for run, name in RUNS]
    cmds.append(["readme", "--check"])
    for cmd in cmds:
        lines.append(("cmd", "$ toolcut " + " ".join(cmd)))
        real = list(cmd)
        if "--out" in real:
            i = real.index("--out") + 1
            real[i] = str(tmp / Path(real[i]).name)
        proc = subprocess.run([TOOLCUT, *real], cwd=ROOT, capture_output=True, text=True, timeout=300)
        if proc.returncode != 0:
            raise SystemExit(f"toolcut {' '.join(cmd)} failed:\n{proc.stdout}{proc.stderr}")
        lines += [("out", s) for s in proc.stdout.splitlines() if s.strip()]
    return lines


def render(lines: list[tuple[str, str]]) -> str:
    times, t = [], 0.5
    for kind, text in lines:
        if kind == "cmd":
            t += CMD_PAUSE
            times.append(t)
            t += len(text) * TYPE_S
        else:
            times.append(t)
            t += OUT_S
    total = round(t + END_S, 2)
    width = int(max(len(s) for _, s in lines) * CHAR + 2 * PAD)
    height = 36 + len(lines) * LINE + PAD
    color = {"note": "#8b949e", "cmd": "#e6edf3", "out": "#7ee787"}
    css, body = [], []
    for i, ((kind, text), at) in enumerate(zip(lines, times, strict=True)):
        on = round(100 * at / total, 2)
        css.append(f"@keyframes k{i}{{0%,{on}%{{opacity:0}}{min(on + 0.01, 100)}%,100%{{opacity:1}}}}"
                   f".l{i}{{animation:k{i} {total}s step-end infinite}}")
        fill = "#f85149" if kind == "out" and ("FAIL" in text or "DIFFERS" in text) else color[kind]
        y = 36 + (i + 1) * LINE - 5
        body.append(f'<text class="l{i}" x="{PAD}" y="{y}" fill="{fill}">{escape(text)}</text>')
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="Terminal recording: toolcut replays one task of a recorded qwen2.5:7b run in shapes A, B, C and D">',
        f"<style>text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:{FONT}px;white-space:pre}}"
        + "".join(css) + "</style>",
        f'<rect width="{width}" height="{height}" rx="8" fill="#0d1117"/>',
        '<circle cx="20" cy="18" r="6" fill="#ff5f56"/><circle cx="40" cy="18" r="6" fill="#ffbd2e"/>'
        '<circle cx="60" cy="18" r="6" fill="#27c93f"/>',
        *body,
        "</svg>",
        "",
    ])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        svg = render(session(Path(tmp)))
    if a.check:
        if not OUT.exists() or OUT.read_text() != svg:
            print("docs/demo.svg is stale. Run scripts/make_demo_svg.py.")
            return 1
        print("docs/demo.svg matches a fresh replay")
        return 0
    OUT.write_text(svg)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
