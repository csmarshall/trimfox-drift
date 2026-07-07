"""Extract a baseline of what a given Firefox build's chrome CSS exposes."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

# A custom-property *definition*: `--foo:` at a declaration.
_VAR_DEF = re.compile(r"(--[A-Za-z0-9_-]+)\s*:")


@dataclass
class Baseline:
    """What one Firefox build's chrome CSS surface looks like."""

    version: str
    defined_vars: set[str] = field(default_factory=set)
    # Lowercased concatenation of all chrome CSS, for cheap "does this selector
    # token appear anywhere?" presence checks. Not serialized (it's large).
    css_text: str = ""

    def var_json(self) -> dict:
        """The serializable part — enough to diff two Firefox versions later."""
        return {"version": self.version, "defined_vars": sorted(self.defined_vars)}


def _omnija_paths(app: Path) -> list[Path]:
    """Firefox ships two omni.ja archives (toolkit + browser)."""
    res = app / "Contents" / "Resources"
    if res.is_dir():  # macOS .app layout
        candidates = [res / "omni.ja", res / "browser" / "omni.ja"]
    else:  # Linux/Windows install dir
        candidates = list(app.rglob("omni.ja"))
    return [p for p in candidates if p.is_file()]


def _read_version(app: Path) -> str:
    ini = app / "Contents" / "Resources" / "application.ini"
    if not ini.is_file():
        ini = next(app.rglob("application.ini"), ini)
    if ini.is_file():
        for line in ini.read_text(errors="ignore").splitlines():
            if line.startswith("Version="):
                return line.split("=", 1)[1].strip()
    return "unknown"


def _read_css_blob(omnija: Path) -> str:
    """All .css members of one omni.ja, concatenated.

    Firefox's omni.ja is an *optimized* jar that Python's zipfile can't read
    ("Bad magic number for central directory"), so shell out to `unzip`, which
    handles it. unzip's `*` matches across `/`, so `*.css` catches every
    stylesheet regardless of depth.
    """
    try:
        proc = subprocess.run(
            ["unzip", "-p", str(omnija), "*.css"],
            capture_output=True,
            check=False,
        )
    except FileNotFoundError as e:  # unzip not installed
        raise RuntimeError(
            "the `unzip` command is required to read Firefox's omni.ja"
        ) from e
    return proc.stdout.decode("utf-8", errors="ignore")


def load_baseline(path: Path) -> Baseline:
    """Load a saved `baseline` snapshot — its var surface only (no css_text)."""
    data = json.loads(path.read_text())
    return Baseline(version=data["version"], defined_vars=set(data["defined_vars"]))


def extract_baseline(app: Path) -> Baseline:
    """Unpack a Firefox app's omni.ja(s) and collect its chrome CSS surface."""
    omnijas = _omnija_paths(app)
    if not omnijas:
        raise FileNotFoundError(f"no omni.ja found under {app}")
    b = Baseline(version=_read_version(app))
    chunks: list[str] = []
    for oj in omnijas:
        css = _read_css_blob(oj)
        chunks.append(css)
        b.defined_vars.update(m.group(1) for m in _VAR_DEF.finditer(css))
    b.css_text = "\n".join(chunks).lower()
    return b
