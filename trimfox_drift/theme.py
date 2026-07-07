"""Extract what a trimfox-style userChrome theme depends on from Firefox."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

# The theme's OWN token namespace — these are defined by the theme, not Firefox,
# so they are not a Firefox dependency.
_OWN_PREFIX = "--tf-"

_VAR_READ = re.compile(r"var\(\s*(--[A-Za-z0-9_-]+)\s*([,)])")  # group 2: ',' = fallback, ')' = bare
# A custom-property *definition* sits at a declaration boundary — start of line,
# or right after `{` or `;` (compact `{ --a: 1; --b: 2 }` blocks). NOT `var(--x)`.
_VAR_SET = re.compile(r"(?m)(?:^|[{;])\s*(--[A-Za-z0-9_-]+)\s*:")
_ID = re.compile(r"#([A-Za-z][A-Za-z0-9_-]*)")
_ANONID = re.compile(r"\[anonid=\"?([A-Za-z][A-Za-z0-9_-]*)\"?\]")
_CLASS = re.compile(r"\.([A-Za-z][A-Za-z0-9_-]{2,})")
# Attribute-VALUE selectors like [checked=true] / [type="search"] — brittle
# across Firefox versions (this is the class of the FF149 findbar regression).
_ATTR_VAL = re.compile(r"\[[A-Za-z][A-Za-z0-9:_-]*\s*[~^$*|]?=\s*\"?[A-Za-z0-9_-]+\"?\]")

# Strip these before extracting selectors/vars, so prose and pref-names in
# comments (e.g. `widget.macos.native-context-menus`) don't leak in as tokens.
_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
# A hex color (`#ececec`) is not an id — drop tokens that are all hex digits.
_HEX = re.compile(r"^[0-9a-fA-F]{3,8}$")

# Theme files to scan (relative to the theme's chrome/ dir).
_FILES = ["userChrome.css", "userContent.css", "dials.css"]
_GLOBS = ["palettes/*.css", "refined-findbar/*.css"]


@dataclass
class ThemeDeps:
    """Everything the theme borrows from Firefox's private chrome."""

    ff_vars_read: set[str] = field(default_factory=set)
    ff_vars_bare: set[str] = field(default_factory=set)   # read >=1x with NO var() fallback
    ff_vars_set: set[str] = field(default_factory=set)
    ids: set[str] = field(default_factory=set)
    anonids: set[str] = field(default_factory=set)
    classes: set[str] = field(default_factory=set)
    attr_values: set[str] = field(default_factory=set)
    files: list[str] = field(default_factory=list)


def _theme_css_files(theme_dir: Path) -> list[Path]:
    root = theme_dir / "chrome" if (theme_dir / "chrome").is_dir() else theme_dir
    out = [root / n for n in _FILES if (root / n).is_file()]
    for g in _GLOBS:
        out.extend(sorted(root.glob(g)))
    return out


def extract_deps(theme_dir: Path) -> ThemeDeps:
    """Scan the theme's CSS and collect its Firefox dependencies."""
    d = ThemeDeps()
    files = _theme_css_files(theme_dir)
    if not files:
        raise FileNotFoundError(f"no theme CSS found under {theme_dir}")
    for path in files:
        text = _COMMENT.sub(" ", path.read_text(errors="ignore"))
        d.files.append(str(path))
        for var, delim in _VAR_READ.findall(text):
            if var.startswith(_OWN_PREFIX):
                continue
            d.ff_vars_read.add(var)
            if delim == ")":   # bare read, no fallback → breaks if Firefox drops it
                d.ff_vars_bare.add(var)
        d.ff_vars_set.update(
            v for v in _VAR_SET.findall(text) if not v.startswith(_OWN_PREFIX)
        )
        d.ids.update(t for t in _ID.findall(text) if not _HEX.match(t))
        d.anonids.update(_ANONID.findall(text))
        d.classes.update(_CLASS.findall(text))
        for m in _ATTR_VAL.finditer(text):
            if not m.group(0).startswith("[anonid"):
                d.attr_values.add(m.group(0))
    return d
