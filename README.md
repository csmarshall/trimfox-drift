# trimfox-drift

A Firefox userChrome theme leans on Firefox's **private** chrome — custom-property
names, selectors, element ids/anonids, and attribute *values* — none of which Firefox
promises to keep stable. When a Firefox update renames or removes one, the theme's rule
silently stops matching, with no error. (Real example: **Firefox 149** switched the
findbar checkbox from `checked="true"` to a boolean `checked`, so every
`[checked=true]` rule went dead overnight.)

`trimfox-drift` extracts what a theme depends on and cross-checks it against a Firefox
build, so that class of breakage is a report instead of a surprise — and so you can see
**what an upcoming Firefox (like "Nova") will break before it ships.**

Built for [trimfox](https://github.com/csmarshall/trimfox), but works on any
userChrome theme that routes its own tokens through a `--tf-*`-style namespace.

## Install

Pure standard library — the only external requirement is the `unzip` command (used to
read Firefox's optimized `omni.ja`, which Python's `zipfile` can't).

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

# Snapshot a build's custom-property surface, to diff versions later
trimfox-drift baseline --firefox /Applications/Firefox.app -o ff152.json

# Diff two snapshots — e.g. current stable vs a Nova Nightly (the payoff)
trimfox-drift diff ff152.json nova.json

# Re-check against a saved baseline — no live Firefox needed (handy for CI or repeat runs)
trimfox-drift check --baseline nova.json
```

`check` exits non-zero when it finds dead dependencies, so it drops into CI.

## What it reports

- **Vars — "will break" vs "handled"** — the theme reads a Firefox custom property the build
  no longer defines, split by risk: a **bare `var(--x)`** *will break* *(high signal)*; a
  **`var(--x, fallback)`** is *handled* — it degrades to the fallback. (This is how the tool
  confirmed trimfox's Nova fix: the patched vars moved from "will break" to "handled".)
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
trimfox-drift diff ff-stable.json ff-nova.json    # vars Nova removed that your theme reads
trimfox-drift check --firefox /Applications/Firefox\ Nightly.app   # direct dead-dep report
```

**A real run, not a hypothetical.** Run against Nova Nightly 154, this flagged three chrome vars
trimfox depended on that Nova removes (`--button-color`, `--urlbar-container-padding`,
`--urlbar-container-border-width`); the two without `var()` fallbacks were then
[fixed in trimfox pre-emptively](https://github.com/csmarshall/trimfox/issues/33) — before
Nova ships.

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
