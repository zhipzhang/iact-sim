"""Command-line interface for iactsim."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    """Entry point for the ``iactsim`` CLI."""
    _ = argv if argv is not None else sys.argv[1:]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
