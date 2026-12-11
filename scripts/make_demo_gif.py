"""Draw docs/demo.gif from the real output of three commands.

Run from the repo root after ./init.sh:

    uv run --no-project --with pillow python scripts/make_demo_gif.py

The commands run when you run this script. A command that fails stops it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
COMMANDS = ["demo --task t07", "sizes --out out/demo/tool_sizes.json", "readme --check"]
OUT = ROOT / "docs/demo.gif"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
ROWS, LINE, PAD = 20, 20, 14
BG, TEXT, PROMPT = (13, 17, 23), (201, 209, 217), (88, 166, 255)


def main() -> None:
    font = ImageFont.truetype(FONT, 15) if Path(FONT).exists() else ImageFont.load_default(15)
    screen: list[tuple[str, tuple[int, int, int]]] = []
    frames, millis = [], []

    def snap(ms: int) -> None:
        img = Image.new("RGB", (760, ROWS * LINE + 2 * PAD), BG)
        draw = ImageDraw.Draw(img)
        for i, (line, colour) in enumerate(screen[-ROWS:]):
            draw.text((PAD, PAD + i * LINE), line, font=font, fill=colour)
        frames.append(img)
        millis.append(ms)

    for command in COMMANDS:
        run = subprocess.run([str(ROOT / ".venv/bin/toolcut"), *command.split()], cwd=ROOT, capture_output=True, text=True,
                             timeout=300, check=True)
        screen.append((f"$ toolcut {command}", PROMPT))
        snap(900)
        screen.extend((line, TEXT) for line in (run.stdout + run.stderr).rstrip().splitlines())
        screen.append(("", TEXT))
        snap(3500)

    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=millis, loop=0, optimize=True)
    print(f"wrote {OUT.relative_to(ROOT)}, {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
