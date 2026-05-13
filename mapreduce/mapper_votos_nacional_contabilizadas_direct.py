#!/usr/bin/env python3
"""Mapper: national votes by agrupacion, only contabilizadas actas.

This file is intentionally self-contained for Hadoop Streaming steps.
"""

from __future__ import annotations

import csv
import sys


IDX_ID = 0
IDX_CODIGO_ESTADO_ACTA = 18
IDX_AD_CODIGO = 24
IDX_AD_DESCRIPCION = 25
IDX_AD_VOTOS = 27


def as_int(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def main() -> int:
    reader = csv.reader(sys.stdin)
    for row in reader:
        if not row or row[IDX_ID] == "id":
            continue
        if len(row) <= IDX_AD_VOTOS:
            continue
        if row[IDX_CODIGO_ESTADO_ACTA] != "C":
            continue

        agrupacion = row[IDX_AD_DESCRIPCION] or row[IDX_AD_CODIGO] or "SIN_AGRUPACION"
        votos = as_int(row[IDX_AD_VOTOS])
        print(f"{agrupacion}\t{votos}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
