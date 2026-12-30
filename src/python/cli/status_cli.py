#!/usr/bin/env python3
"""最薄のエントリポイント(was pipeline/status.py)。"""
from __future__ import annotations

from controllers.status_controller import StatusController


def main() -> int:
    return StatusController().handle()


if __name__ == "__main__":
    raise SystemExit(main())
