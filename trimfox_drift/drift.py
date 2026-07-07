"""Cross-check theme dependencies against a Firefox baseline."""

from __future__ import annotations

from dataclasses import dataclass, field

from .firefox import Baseline
from .theme import ThemeDeps


@dataclass
class Report:
    ff_version: str
    dead_vars_hard: list[str] = field(default_factory=list)  # read w/o fallback -> WILL break
    dead_vars_soft: list[str] = field(default_factory=list)  # read w/ fallback -> degrades safely
    dead_ids: list[str] = field(default_factory=list)
    dead_anonids: list[str] = field(default_factory=list)
    dead_classes: list[str] = field(default_factory=list)
    attr_assumptions: list[str] = field(default_factory=list)
    selectors_checked: bool = True
    stats: dict = field(default_factory=dict)

    @property
    def clean(self) -> bool:
        # "Handled" (soft) dead vars have a fallback, so they don't count against clean.
        return not (
            self.dead_vars_hard or self.dead_ids or self.dead_anonids or self.dead_classes
        )


def check(deps: ThemeDeps, baseline: Baseline) -> Report:
    """Report theme dependencies that Firefox no longer provides.

    Dead vars are split by risk: a bare ``var(--x)`` read WILL break if Firefox
    drops ``--x``; a ``var(--x, fallback)`` read degrades to the fallback, so it's
    handled. Dead ids/anonids/classes are a heuristic (an element can exist without
    being styled by that name). Selector checks need the full chrome CSS, so they're
    skipped when checking against a var-only saved baseline.
    """
    css = baseline.css_text  # already lowercased ("" for a saved --baseline)

    def missing(tok: str) -> bool:
        return tok.lower() not in css

    # A var the theme both reads AND sets is its own helper, not a Firefox dep.
    ff_read = deps.ff_vars_read - deps.ff_vars_set
    dead = [v for v in sorted(ff_read) if v not in baseline.defined_vars]

    r = Report(ff_version=baseline.version, selectors_checked=bool(css))
    r.dead_vars_hard = [v for v in dead if v in deps.ff_vars_bare]
    r.dead_vars_soft = [v for v in dead if v not in deps.ff_vars_bare]
    if css:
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
