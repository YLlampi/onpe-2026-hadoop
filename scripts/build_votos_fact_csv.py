#!/usr/bin/env python3
"""Build a denormalized vote-detail CSV from the full idEleccion=10 tables."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from json_to_full_csv import ACTA_FIELDS


DETAIL_FIELDS = [
    "detalle_index",
    "adAgrupacionPolitica",
    "adPosicion",
    "adCodigo",
    "adDescripcion",
    "adEstado",
    "adVotos",
    "adTotalVotosValidos",
    "adCargo",
    "adPorcentajeVotosValidos",
    "adPorcentajeVotosEmitidos",
    "adGrafico",
    "detalle_extra_json",
]

OUTPUT_FIELDS = ACTA_FIELDS + DETAIL_FIELDS


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Join actas_id10_full.csv and detalles_id10_full.csv into one vote fact table."
    )
    parser.add_argument(
        "--actas",
        default="data/full_id10/actas_id10_full.csv",
        help="Path to actas CSV.",
    )
    parser.add_argument(
        "--detalles",
        default="data/full_id10/detalles_id10_full.csv",
        help="Path to detalles CSV.",
    )
    parser.add_argument(
        "--output",
        default="data/full_id10/votos_detalle_id10_full.csv",
        help="Output denormalized CSV path.",
    )
    parser.add_argument(
        "--progress-every",
        type=int,
        default=500000,
        help="Print progress every N detail rows. Use 0 to disable.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    actas_by_id: dict[str, dict[str, str]] = {}
    with Path(args.actas).open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            actas_by_id[row["id"]] = row

    rows_written = 0
    missing_actas = 0
    with (
        Path(args.detalles).open("r", encoding="utf-8", newline="") as detalles_file,
        output_path.open("w", encoding="utf-8", newline="") as output_file,
    ):
        reader = csv.DictReader(detalles_file)
        writer = csv.DictWriter(output_file, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()

        for detalle in reader:
            acta = actas_by_id.get(detalle["acta_id"])
            if acta is None:
                missing_actas += 1
                continue

            writer.writerow(
                {
                    **{field: acta.get(field, "") for field in ACTA_FIELDS},
                    **{field: detalle.get(field, "") for field in DETAIL_FIELDS},
                }
            )
            rows_written += 1
            if args.progress_every and rows_written % args.progress_every == 0:
                print(f"progress rows={rows_written} missing_actas={missing_actas}")

    print(
        f"done rows={rows_written} missing_actas={missing_actas} output={output_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
