"""Smoke tests for theme dependency extraction."""

from __future__ import annotations

from pathlib import Path

from trimfox_drift.theme import extract_deps


def test_extract_distinguishes_theme_and_firefox_vars(tmp_path: Path) -> None:
    chrome = tmp_path / "chrome"
    chrome.mkdir()
    (chrome / "userChrome.css").write_text(
        """
        /* a comment mentioning widget.macos.native-context-menus should NOT leak */
        :root {
          --tf-surface: #202020;                 /* theme's own — not a FF dep */
          --toolbar-bgcolor: var(--tf-surface) !important;   /* reads a FF var */
        }
        #urlbar-input { color: #ececec; }         /* #ececec is a color, not an id */
        findbar checkbox[checked=true] { color: red; }
        .x { width: var(--ff-bare); height: var(--ff-fallback, 1px); }
        """
    )
    d = extract_deps(tmp_path)

    assert "--toolbar-bgcolor" in d.ff_vars_set     # theme overrides a FF var
    assert "--tf-surface" not in d.ff_vars_read     # own namespace excluded
    assert "urlbar-input" in d.ids
    assert "ececec" not in d.ids                    # hex color filtered
    assert "native-context-menus" not in d.classes  # comment stripped
    assert "[checked=true]" in d.attr_values         # brittle assumption caught
    assert "--ff-bare" in d.ff_vars_bare             # bare read -> at risk if FF drops it
    assert "--ff-fallback" in d.ff_vars_read
    assert "--ff-fallback" not in d.ff_vars_bare     # has a fallback -> handled
