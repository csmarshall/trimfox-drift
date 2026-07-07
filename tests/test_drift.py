"""Tests for drift detection and the accepted-drift allowlist."""

from __future__ import annotations

from trimfox_drift.drift import check
from trimfox_drift.firefox import Baseline
from trimfox_drift.theme import ThemeDeps


def _deps() -> ThemeDeps:
    # Theme reads a var Firefox will drop (bare, no fallback) and one it still defines.
    return ThemeDeps(
        ff_vars_read={"--button-bgcolor", "--toolbar-bgcolor"},
        ff_vars_bare={"--button-bgcolor"},
    )


def _baseline() -> Baseline:
    # Firefox defines --toolbar-bgcolor but NOT --button-bgcolor -> the latter is dead.
    return Baseline(version="152.0", defined_vars={"--toolbar-bgcolor"})


def test_dead_hard_var_is_reported() -> None:
    r = check(_deps(), _baseline())
    assert r.dead_vars_hard == ["--button-bgcolor"]
    assert not r.clean


def test_known_allowlist_suppresses_accepted_drift() -> None:
    accepted = check(_deps(), _baseline()).as_known()
    assert accepted["dead_vars_hard"] == ["--button-bgcolor"]

    r = check(_deps(), _baseline(), known=accepted)
    assert r.dead_vars_hard == []  # the accepted item is gone
    assert r.suppressed == 1
    assert r.clean  # nothing NEW since the allowlist was captured


def test_known_allowlist_still_flags_new_drift() -> None:
    # Allowlist accepts the OLD dead var; a NEW dead var must still surface.
    accepted = {"dead_vars_hard": ["--button-bgcolor"]}
    deps = ThemeDeps(
        ff_vars_read={"--button-bgcolor", "--new-removed-var"},
        ff_vars_bare={"--button-bgcolor", "--new-removed-var"},
    )
    r = check(deps, _baseline(), known=accepted)
    assert r.dead_vars_hard == ["--new-removed-var"]
    assert r.suppressed == 1
    assert not r.clean
