#!/usr/bin/env python3
"""Reducer that sums integer values for each key."""

from __future__ import annotations

import sys


def as_int(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def emit(key: str | None, total: int) -> None:
    if key is not None:
        print(f"{key}\t{total}")


def main() -> int:
    current_key: str | None = None
    current_total = 0

    for line in sys.stdin:
        line = line.rstrip("\n")
        if not line:
            continue
        try:
            key, value = line.rsplit("\t", 1)
        except ValueError:
            continue

        if current_key is None:
            current_key = key
            current_total = as_int(value)
        elif key == current_key:
            current_total += as_int(value)
        else:
            emit(current_key, current_total)
            current_key = key
            current_total = as_int(value)

    emit(current_key, current_total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
