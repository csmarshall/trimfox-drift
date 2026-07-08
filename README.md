# trimfox-drift

[![CI](https://github.com/csmarshall/trimfox-drift/actions/workflows/ci.yml/badge.svg)](https://github.com/csmarshall/trimfox-drift/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/cs_marshall)
[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub-ea4aaa?logo=github-sponsors)](https://github.com/sponsors/csmarshall)

A Firefox userChrome theme leans on Firefox's **private** chrome — custom-property
names, selectors, element ids/anonids, and attribute *values* — none of which Firefox
promises to keep stable. When a Firefox update renames or removes one, the theme's rule
silently stops matching, with no error. (Real example: **Firefox 149** switched the
findbar checkbox from `checked="true"` to a boolean `checked`, so every
`[checked=true]` rule went dead overnight.)

`trimfox-drift` extracts what a theme depends on and cross-checks it against a Firefox
build, so that class of breakage is a report instead of a surprise — and so you can see
**what an upcoming Firefox (like "Nova") may break, before it reaches release.**

Built for and tuned to [trimfox](https://github.com/csmarshall/trimfox): it scans a fixed
file list and treats `--tf-`-prefixed vars as theme-owned, so pointing it at another theme
currently means editing those constants in `theme.py`.

## Install

Pure standard library — the only external requirement is the `unzip` command (used to
read Firefox's optimized `omni.ja`, which Python's `zipfile` can't open).

```sh
git clone https://github.com/csmarshall/trimfox-drift.git
cd trimfox-drift
python3 -m trimfox_drift --help          # run in place, no install
# or: pip install -e .   → then `trimfox-drift --help`
```

## Usage

```sh
# Check a theme against a Firefox build (defaults: ~/work/trimfox and /Applications/Firefox.app)
trimfox-drift check --theme ~/work/trimfox --firefox /Applications/Firefox.app

# Snapshot a build's custom-property surface, to diff versions later (one per build)
trimfox-drift baseline --firefox /Applications/Firefox.app          -o ff152.json
trimfox-drift baseline --firefox "/Applications/Firefox Nightly.app" -o nova.json

# Diff two snapshots — e.g. current stable vs a Nova Nightly (the payoff)
trimfox-drift diff ff152.json nova.json

# Re-check against a saved baseline — no live Firefox needed (vars only; selector checks need live Firefox)
trimfox-drift check --baseline nova.json

# Snapshot the CURRENT drift as an accepted-drift allowlist, then report only what's NEW
trimfox-drift check --firefox /Applications/Firefox.app --write-known accepted-drift.json
trimfox-drift check --firefox /Applications/Firefox.app --known accepted-drift.json
```

`check` exits non-zero on will-break vars or missing selectors (handled vars don't count),
so it drops into CI. The id/anonid/class checks are heuristic, though, so a first run against
a real theme is often noisy.

That's what the **accepted-drift allowlist** (`--known`) is for: it suppresses dependencies
you've already triaged — pre-existing dead vars, heuristic false-positives — so `check` exits
non-zero only when drift appears *since* the allowlist was captured. That's what makes an
unattended, scheduled run signal instead of noise (see below).

## What it reports

- **Vars — "will break" vs "handled"** — the theme reads a Firefox custom property the build
  no longer defines, split by risk: a **bare `var(--x)`** *will break* *(high signal)*; a
  **`var(--x, fallback)`** is *handled* — it degrades to the fallback. (This is how the tool
  showed trimfox's Nova patch took effect: the vars moved from "will break" to "handled".)
- **Missing ids / anonids / classes** *(heuristic)* — the token doesn't appear anywhere in
  Firefox's chrome CSS, so the element was likely renamed/removed. But an element can exist
  without being styled by that name (many anonids are created in JS), so treat as "review".
- **Attribute-value assumptions** — every `[attr=value]` the theme relies on (like
  `[type="search"]`). Firefox occasionally changes these out from under you (the FF149 case);
  re-verify the list after a Firefox update.

## The Nova workflow

Firefox's 2026 "Nova" redesign is already in Nightly. To triage what it breaks in your theme:

```sh
trimfox-drift baseline --firefox /Applications/Firefox.app         -o ff-stable.json
trimfox-drift baseline --firefox /Applications/Firefox\ Nightly.app -o ff-nova.json
trimfox-drift diff ff-stable.json ff-nova.json    # all vars Nova removed — any your theme reads will break
trimfox-drift check --firefox /Applications/Firefox\ Nightly.app   # direct dead-dep report
```

**A real run, not a hypothetical.** Run against Nova Nightly 154, this flagged three chrome vars
trimfox depended on that Nova removed (`--button-color`, `--urlbar-container-padding`,
`--urlbar-container-border-width`); the two without `var()` fallbacks were then
[fixed in trimfox pre-emptively](https://github.com/csmarshall/trimfox/issues/33) — ahead of
any Nova release.

## Keeping itself up to date — the scheduled monitor

Drift is only useful if you hear about it *when it happens*, not when a user files a bug.
So the pattern this tool is built for is a **scheduled CI check**, modeled on
[gluetun-monitor](https://github.com/csmarshall/gluetun-monitor)'s `base-drift` workflow
(resolve the current upstream state, compare to a pinned baseline, act on a delta):

1. Commit an accepted-drift allowlist (`--write-known` → `.github/accepted-drift.json`).
2. A weekly workflow downloads a fresh Firefox — **release *and* nightly** — and runs
   `check --known .github/accepted-drift.json`.
3. If new drift surfaces, it opens an issue. Triage it: fix the theme, or, if the drift is
   acceptable, add the item to the allowlist. (A CSS fix needs human judgment, so it *alerts*
   rather than auto-committing — the one place it diverges from gluetun-monitor's auto-fix.)

trimfox itself runs exactly this:
[`.github/workflows/firefox-drift.yml`](https://github.com/csmarshall/trimfox/blob/main/.github/workflows/firefox-drift.yml).
The nightly leg is the Nova early-warning channel; the release leg guards what users run today.

## Limitations

MVP, deliberately simple: regex extraction (not a full CSS parser), CSS-only baseline (so
JS-created anonids and JS-set vars can show as false positives — hence the "heuristic"
label), and presence-based selector checks. It's a triage aid, not a proof.

## Disclosure

Built with AI assistance (Anthropic's Claude) as a companion to trimfox. The theme itself
started from years of hand-tuned human config; this tool is newer and mostly AI-authored,
reviewed and driven by a human.

## License

MIT — see [LICENSE](LICENSE).
