#!/usr/bin/env python3
"""Append one ONPE mesa JSON into the full idEleccion=10 CSV tables."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from build_votos_fact_csv import DETAIL_FIELDS, OUTPUT_FIELDS
from json_to_full_csv import (
    ACTA_FIELDS,
    CANDIDATO_FIELDS,
    DETALLE_FIELDS,
    LINEA_TIEMPO_FIELDS,
    acta_row,
    candidato_row,
    detalle_row,
    linea_tiempo_row,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Append one JSON file to full CSV tables.")
    parser.add_argument("--json", required=True, help="Path to the mesa JSON file.")
    parser.add_argument("--output-dir", default="data/full_id10", help="Full CSV directory.")
    parser.add_argument("--id-eleccion", type=int, default=10, help="Election id to append.")
    return parser.parse_args()


def existing_acta_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open("r", encoding="utf-8", newline="") as handle:
        return {row["id"] for row in csv.DictReader(handle)}


def append_rows(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writerows(rows)


def fact_row(acta: dict[str, Any], detalle: dict[str, Any]) -> dict[str, Any]:
    return {
        **{field: acta.get(field, "") for field in ACTA_FIELDS},
        **{field: detalle.get(field, "") for field in DETAIL_FIELDS},
    }


def main() -> int:
    args = parse_args()
    json_path = Path(args.json)
    output_dir = Path(args.output_dir)

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, list):
        raise ValueError(f"JSON does not contain a data list: {json_path}")

    actas_csv = output_dir / "actas_id10_full.csv"
    detalles_csv = output_dir / "detalles_id10_full.csv"
    candidatos_csv = output_dir / "candidatos_id10_full.csv"
    linea_csv = output_dir / "linea_tiempo_id10_full.csv"
    votos_csv = output_dir / "votos_detalle_id10_full.csv"

    seen_actas = existing_acta_ids(actas_csv)

    actas_rows: list[dict[str, Any]] = []
    detalles_rows: list[dict[str, Any]] = []
    candidatos_rows: list[dict[str, Any]] = []
    linea_rows: list[dict[str, Any]] = []
    votos_rows: list[dict[str, Any]] = []
    skipped_duplicates = 0

    for acta in data:
        if not isinstance(acta, dict) or acta.get("idEleccion") != args.id_eleccion:
            continue

        acta_id = str(acta.get("id", ""))
        if acta_id in seen_actas:
            skipped_duplicates += 1
            continue

        actas_rows.append(acta_row(acta))

        detalles = acta.get("detalle")
        if isinstance(detalles, list):
            for detalle_index, detalle in enumerate(detalles):
                if not isinstance(detalle, dict):
                    continue
                detalles_rows.append(detalle_row(acta, detalle, detalle_index))
                votos_rows.append(fact_row(acta_row(acta), detalle_row(acta, detalle, detalle_index)))

                candidatos = detalle.get("candidato")
                if isinstance(candidatos, list):
                    for candidato_index, candidato in enumerate(candidatos):
                        if not isinstance(candidato, dict):
                            continue
                        candidatos_rows.append(
                            candidato_row(
                                acta,
                                detalle,
                                candidato,
                                detalle_index,
                                candidato_index,
                            )
                        )

        linea_tiempo = acta.get("lineaTiempo")
        if isinstance(linea_tiempo, list):
            for evento_index, evento in enumerate(linea_tiempo):
                if not isinstance(evento, dict):
                    continue
                linea_rows.append(linea_tiempo_row(acta, evento, evento_index))

    append_rows(actas_csv, ACTA_FIELDS, actas_rows)
    append_rows(detalles_csv, DETALLE_FIELDS, detalles_rows)
    append_rows(candidatos_csv, CANDIDATO_FIELDS, candidatos_rows)
    append_rows(linea_csv, LINEA_TIEMPO_FIELDS, linea_rows)
    append_rows(votos_csv, OUTPUT_FIELDS, votos_rows)

    print(
        "done "
        f"actas={len(actas_rows)} detalles={len(detalles_rows)} "
        f"candidatos={len(candidatos_rows)} linea_tiempo={len(linea_rows)} "
        f"votos_fact={len(votos_rows)} skipped_duplicates={skipped_duplicates}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
