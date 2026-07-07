"""Cross-check theme dependencies against a Firefox baseline."""

from __future__ import annotations

from dataclasses import dataclass, field

from .firefox import Baseline
from .theme import ThemeDeps

# The report fields an accepted-drift allowlist can suppress.
_KNOWN_KEYS = ("dead_vars_hard", "dead_vars_soft", "dead_ids", "dead_anonids", "dead_classes")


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
    suppressed: int = 0  # items hidden because they're in the accepted-drift allowlist
    stats: dict[str, int] = field(default_factory=dict)

    @property
    def clean(self) -> bool:
        # "Handled" (soft) dead vars have a fallback, so they don't count against clean.
        return not (self.dead_vars_hard or self.dead_ids or self.dead_anonids or self.dead_classes)

    def as_known(self) -> dict[str, list[str]]:
        """Serialize this run's drift as an accepted-drift allowlist.

        Feed the result back in via ``--known`` and a later run reports only drift
        that appeared *since* — the mechanism the scheduled monitor uses to alert on
        new breakage without crying wolf over pre-existing, already-triaged drift.
        """
        return {k: list(getattr(self, k)) for k in _KNOWN_KEYS}


def check(deps: ThemeDeps, baseline: Baseline, known: dict[str, list[str]] | None = None) -> Report:
    """Report theme dependencies that Firefox no longer provides.

    Dead vars are split by risk: a bare ``var(--x)`` read WILL break if Firefox
    drops ``--x``; a ``var(--x, fallback)`` read degrades to the fallback, so it's
    handled. Dead ids/anonids/classes are a heuristic (an element can exist without
    being styled by that name). Selector checks need the full chrome CSS, so they're
    skipped when checking against a var-only saved baseline.

    ``known`` is an accepted-drift allowlist (see :meth:`Report.as_known`): any listed
    item is dropped from the report and counted in ``suppressed``, so ``clean`` reflects
    only drift that appeared since the allowlist was captured.
    """
    css = baseline.css_text  # already lowercased ("" for a saved --baseline)

    def missing(tok: str) -> bool:
        return tok.lower() not in css

    # A var the theme both reads AND sets is its own helper, not a Firefox dep.
    ff_read = deps.ff_vars_read - deps.ff_vars_set
    dead = [v for v in sorted(ff_read) if v not in baseline.defined_vars]

    found: dict[str, list[str]] = {
        "dead_vars_hard": [v for v in dead if v in deps.ff_vars_bare],
        "dead_vars_soft": [v for v in dead if v not in deps.ff_vars_bare],
        "dead_ids": [t for t in sorted(deps.ids) if missing(t)] if css else [],
        "dead_anonids": [t for t in sorted(deps.anonids) if missing(t)] if css else [],
        "dead_classes": [t for t in sorted(deps.classes) if missing(t)] if css else [],
    }

    suppressed = 0
    if known:
        for key, items in found.items():
            accepted = set(known.get(key, ()))
            kept = [i for i in items if i not in accepted]
            suppressed += len(items) - len(kept)
            found[key] = kept

    r = Report(ff_version=baseline.version, selectors_checked=bool(css), suppressed=suppressed)
    for key, items in found.items():
        setattr(r, key, items)
    r.attr_assumptions = sorted(deps.attr_values)
    r.stats = {
        "ff_vars_read": len(ff_read),
        "ids": len(deps.ids),
        "anonids": len(deps.anonids),
        "classes": len(deps.classes),
        "ff_defined_vars": len(baseline.defined_vars),
    }
    return r
