"""DeskBoost 入口."""

from __future__ import annotations

import sys


def main() -> int:
    if "--version" in sys.argv:
        from deskboost import __version__

        print(f"DeskBoost {__version__}")
        return 0
    from deskboost.app import run

    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
