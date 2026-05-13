#!/usr/bin/env python3
"""Mapper for acta aggregations over actas_id10_full.csv."""

from __future__ import annotations

import argparse
import csv
import sys


IDX_ID = 0
IDX_ID_UBIGEO = 7
IDX_CODIGO_ESTADO_ACTA = 18
IDX_DESCRIPCION_ESTADO_ACTA = 19


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Emit key/1 pairs for acta counts.")
    parser.add_argument(
        "--group",
        choices=["estado", "ubigeo", "ubigeo_estado"],
        default="estado",
        help="Aggregation key to emit.",
    )
    parser.add_argument(
        "--codigo-estado",
        default="",
        help="Optional acta state filter, for example C for contabilizadas.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    reader = csv.reader(sys.stdin)

    for row in reader:
        if not row or row[IDX_ID] == "id":
            continue
        if len(row) <= IDX_DESCRIPCION_ESTADO_ACTA:
            continue
        if args.codigo_estado and row[IDX_CODIGO_ESTADO_ACTA] != args.codigo_estado:
            continue

        if args.group == "estado":
            key = row[IDX_DESCRIPCION_ESTADO_ACTA] or row[IDX_CODIGO_ESTADO_ACTA] or "SIN_ESTADO"
        elif args.group == "ubigeo":
            key = row[IDX_ID_UBIGEO] or "SIN_UBIGEO"
        else:
            key = (
                f"{row[IDX_ID_UBIGEO] or 'SIN_UBIGEO'}|"
                f"{row[IDX_DESCRIPCION_ESTADO_ACTA] or row[IDX_CODIGO_ESTADO_ACTA] or 'SIN_ESTADO'}"
            )

        print(f"{key}\t1")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
