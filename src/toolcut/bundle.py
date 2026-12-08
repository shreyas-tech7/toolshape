"""The replay cache. A record run keeps one JSON fixture per item. Committed runs pack them into one gzipped file."""

from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path

BUNDLE = "fixtures.json.gz"


def pack_fixtures(run_dir: Path) -> Path:
    """Write <run_dir>/fixtures.json.gz (file name to fixture) and remove <run_dir>/fixtures/."""
    folder = run_dir / "fixtures"
    items = {p.name: json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))}
    out = run_dir / BUNDLE
    out.write_bytes(gzip.compress(json.dumps(items, sort_keys=True, separators=(",", ":")).encode(), mtime=0))
    shutil.rmtree(folder)
    return out


def unpack_fixtures(run_dir: Path, dst: Path) -> None:
    """Put the run's fixtures in <dst>/fixtures/, from the bundle or by copying the folder."""
    target = dst / "fixtures"
    if target.exists():
        shutil.rmtree(target)
    if (run_dir / BUNDLE).is_file():
        target.mkdir(parents=True)
        for name, fixture in json.loads(gzip.decompress((run_dir / BUNDLE).read_bytes())).items():
            (target / name).write_text(json.dumps(fixture, indent=1, sort_keys=True))
    elif (run_dir / "fixtures").is_dir():
        shutil.copytree(run_dir / "fixtures", target)
    else:
        raise FileNotFoundError(f"{run_dir} has neither {BUNDLE} nor a fixtures folder")


def run_dirs(root: Path) -> list[Path]:
    """Every committed real-model run folder: results/record/<run_id>/<model>-s<seed>/ with a state.json."""
    base = root / "results" / "record"
    return sorted(p.parent for p in base.glob("*/*/state.json")) if base.exists() else []
