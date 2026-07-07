"""Allow `python -m trimfox_drift`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
