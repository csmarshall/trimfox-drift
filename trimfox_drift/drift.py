"""Cross-check theme dependencies against a Firefox baseline."""

from __future__ import annotations

from dataclasses import dataclass, field

from .firefox import Baseline
from .theme import ThemeDeps


@dataclass
class Report:
    ff_version: str
    dead_vars: list[str] = field(default_factory=list)
    dead_ids: list[str] = field(default_factory=list)
    dead_anonids: list[str] = field(default_factory=list)
    dead_classes: list[str] = field(default_factory=list)
    attr_assumptions: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def clean(self) -> bool:
        return not (
            self.dead_vars or self.dead_ids or self.dead_anonids or self.dead_classes
        )


def check(deps: ThemeDeps, baseline: Baseline) -> Report:
    """Report theme dependencies that Firefox no longer provides.

    Dead *vars* are high-signal: the theme reads a Firefox custom property that
    the current build's chrome CSS never defines (renamed/removed, or now set
    only from JS). Dead *ids/anonids/classes* are a heuristic — the token does
    not appear anywhere in Firefox's chrome CSS, so the element was likely
    renamed or removed; but an element can exist without being styled by that
    name, so treat these as "review", not "broken".
    """
    css = baseline.css_text  # already lowercased

    def missing(tok: str) -> bool:
        return tok.lower() not in css

    # A var the theme both reads AND sets is its own (non `--tf-` namespaced)
    # helper, not a Firefox dependency — exclude it from the dead-var check.
    ff_read = deps.ff_vars_read - deps.ff_vars_set

    r = Report(ff_version=baseline.version)
    r.dead_vars = [v for v in sorted(ff_read) if v not in baseline.defined_vars]
    r.dead_ids = [t for t in sorted(deps.ids) if missing(t)]
    r.dead_anonids = [t for t in sorted(deps.anonids) if missing(t)]
    r.dead_classes = [t for t in sorted(deps.classes) if missing(t)]
    r.attr_assumptions = sorted(deps.attr_values)
    r.stats = {
        "ff_vars_read": len(ff_read),
        "ids": len(deps.ids),
        "anonids": len(deps.anonids),
        "classes": len(deps.classes),
        "ff_defined_vars": len(baseline.defined_vars),
    }
    return r
