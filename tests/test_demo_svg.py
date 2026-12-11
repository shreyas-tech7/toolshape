"""docs/demo.svg is a current recording of a real replay run and sits near the top of the README."""

import subprocess
import sys
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_demo_svg_is_current():
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/make_demo_svg.py"), "--check"], capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_demo_svg_is_valid_and_shows_every_shape():
    svg = (ROOT / "docs/demo.svg").read_text()
    xml.dom.minidom.parseString(svg)
    for shape in "ABCD":
        assert f"shape {shape} seed" in svg, shape
    assert "0 outcome differences" in svg and "<script" not in svg


def test_readme_shows_the_demo_near_the_top():
    text = (ROOT / "README.md").read_text()
    assert "(docs/demo.svg)" in text.split("## The problem")[0]
