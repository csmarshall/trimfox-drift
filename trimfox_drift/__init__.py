"""trimfox-drift — detect when a Firefox userChrome theme's dependencies drift.

A userChrome theme (like trimfox) leans on Firefox's *private* chrome vars,
selectors, and element ids/anonids — none of which Firefox promises to keep
stable. When Firefox renames or removes one, the theme's rule silently stops
matching (e.g. the FF149 `[checked=true]` -> `[checked]` change). This tool
extracts what a theme depends on and cross-checks it against a Firefox build.
"""

__version__ = "0.1.0"
