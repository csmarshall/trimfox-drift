"""Command-line entry point for trimfox-drift."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from .drift import Report, check
from .firefox import extract_baseline, load_baseline
from .theme import extract_deps

_DEFAULT_FIREFOX = Path("/Applications/Firefox.app")
_DEFAULT_THEME = Path.home() / "work" / "trimfox"


def _print_report(r: Report) -> None:
    print(f"trimfox-drift — checked against Firefox {r.ff_version}")
    print(
        f"  theme reads {r.stats['ff_vars_read']} Firefox vars; targets "
        f"{r.stats['ids']} ids / {r.stats['anonids']} anonids / "
        f"{r.stats['classes']} classes\n"
    )

    def section(title: str, items: list[str], note: str = "") -> None:
        if not items:
            return
        print(f"  {title} ({len(items)}){note}:")
        for it in items:
            print(f"    - {it}")
        print()

    section(
        "WILL BREAK — read with NO var() fallback, and Firefox no longer defines it",
        r.dead_vars_hard,
        "  [high signal]",
    )
    section(
        "Handled — read WITH a var() fallback, so it degrades to the fallback if absent",
        r.dead_vars_soft,
        "  [ok / informational]",
    )
    if not r.selectors_checked:
        print("  (selector checks skipped — a saved --baseline has vars only, not full CSS)\n")
    section("Missing ids — not in Firefox's chrome CSS", r.dead_ids, "  [heuristic]")
    section("Missing anonids", r.dead_anonids, "  [heuristic]")
    section("Missing classes", r.dead_classes, "  [heuristic]")

    if r.attr_assumptions:
        print(
            f"  Attribute-value assumptions ({len(r.attr_assumptions)}) — brittle "
            "across Firefox versions (this is the class of the FF149 "
            "[checked=true]->[checked] regression). Re-verify after a Firefox update:"
        )
        for a in r.attr_assumptions:
            print(f"    - {a}")
        print()

    if r.suppressed:
        print(f"  ({r.suppressed} known item(s) suppressed via --known — showing only drift since the allowlist)\n")

    print(
        "  ✓ No new dead vars or missing selectors — deps look intact."
        if r.clean
        else "  ✗ Drift found — review the items above."
    )


def cmd_check(args: argparse.Namespace) -> int:
    deps = extract_deps(Path(args.theme))
    baseline = load_baseline(Path(args.baseline)) if args.baseline else extract_baseline(Path(args.firefox))

    if args.write_known:
        # Snapshot the CURRENT full drift as an accepted-drift allowlist (no suppression).
        snapshot = check(deps, baseline).as_known()
        total = sum(len(v) for v in snapshot.values())
        Path(args.write_known).write_text(json.dumps(snapshot, indent=2) + "\n")
        print(f"wrote accepted-drift allowlist ({total} items, Firefox {baseline.version}) -> {args.write_known}")
        return 0

    known = json.loads(Path(args.known).read_text()) if args.known else None
    report = check(deps, baseline, known)
    _print_report(report)
    return 0 if report.clean else 1


def cmd_baseline(args: argparse.Namespace) -> int:
    baseline = extract_baseline(Path(args.firefox))
    Path(args.output).write_text(json.dumps(baseline.var_json(), indent=2) + "\n")
    print(f"wrote baseline for Firefox {baseline.version} ({len(baseline.defined_vars)} vars) -> {args.output}")
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    old = json.loads(Path(args.old).read_text())
    new = json.loads(Path(args.new).read_text())
    ov, nv = set(old["defined_vars"]), set(new["defined_vars"])
    removed, added = sorted(ov - nv), sorted(nv - ov)
    print(f"Firefox {old['version']} -> {new['version']}")
    print(f"  {len(removed)} vars removed, {len(added)} added\n")
    if removed:
        print("  REMOVED (a theme reading these would break):")
        for v in removed:
            print(f"    - {v}")
        print()
    if added:
        print(f"  ADDED ({len(added)} new vars a theme could adopt): see the JSON.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="trimfox-drift",
        description="Detect when a userChrome theme's Firefox dependencies drift.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="check a theme against a Firefox build")
    c.add_argument("--theme", default=str(_DEFAULT_THEME), help="theme repo dir")
    c.add_argument("--firefox", default=str(_DEFAULT_FIREFOX), help="Firefox.app / install dir")
    c.add_argument("--baseline", help="check against a saved baseline .json instead of live Firefox")
    c.add_argument("--known", help="accepted-drift allowlist .json; report only drift that appeared since")
    c.add_argument("--write-known", help="write the current drift as an accepted-drift allowlist to this path")
    c.set_defaults(func=cmd_check)

    b = sub.add_parser("baseline", help="snapshot a Firefox build's var surface (to diff later)")
    b.add_argument("--firefox", default=str(_DEFAULT_FIREFOX))
    b.add_argument("-o", "--output", required=True)
    b.set_defaults(func=cmd_baseline)

    d = sub.add_parser("diff", help="diff two baseline snapshots (e.g. current vs Nova Nightly)")
    d.add_argument("old", help="older baseline .json")
    d.add_argument("new", help="newer baseline .json")
    d.set_defaults(func=cmd_diff)

    args = p.parse_args(argv)
    return int(args.func(args))
