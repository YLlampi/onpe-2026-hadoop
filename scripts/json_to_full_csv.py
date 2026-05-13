#!/usr/bin/env python3
"""
Convert ONPE mesa JSON files into normalized CSV tables for data analysis.

This script keeps every idEleccion=10 acta regardless of acta state. Nested
arrays are written as separate CSV files so the original structure is not
collapsed into a reduced vote-only dataset.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Iterable, TextIO


ACTA_FIELDS = [
    "id",
    "idMesa",
    "codigoMesa",
    "numeroCopia",
    "idUbigeoEleccion",
    "idEleccion",
    "idAmbitoGeografico",
    "idUbigeo",
    "centroPoblado",
    "nombreLocalVotacion",
    "codigoLocalVotacion",
    "totalElectoresHabiles",
    "totalVotosEmitidos",
    "totalVotosValidos",
    "totalAsistentes",
    "porcentajeParticipacionCiudadana",
    "estadoActa",
    "estadoComputo",
    "codigoEstadoActa",
    "descripcionEstadoActa",
    "acta_extra_json",
]

DETALLE_FIELDS = [
    "acta_id",
    "acta_idMesa",
    "acta_codigoMesa",
    "acta_idEleccion",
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

CANDIDATO_FIELDS = [
    "acta_id",
    "acta_idMesa",
    "acta_codigoMesa",
    "acta_idEleccion",
    "detalle_index",
    "detalle_adCodigo",
    "detalle_adDescripcion",
    "candidato_index",
    "id",
    "lista",
    "votos",
    "posicionOpcionVoto",
    "codigoOpcionVoto",
    "descripcionOpcionVoto",
    "posicion",
    "porcentajeVotosValidos",
    "porcentajeVotosEmitidos",
    "candidato_extra_json",
]

LINEA_TIEMPO_FIELDS = [
    "acta_id",
    "acta_idMesa",
    "acta_codigoMesa",
    "acta_idEleccion",
    "lineaTiempo_index",
    "codigoEstadoActa",
    "descripcionEstadoActa",
    "descripcionEstadoActaResolucion",
    "fechaRegistro",
    "lineaTiempo_extra_json",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert ONPE raw JSON files into complete normalized CSVs."
    )
    parser.add_argument("--input-dir", default="raw_json", help="Directory with JSON files.")
    parser.add_argument(
        "--output-dir",
        default="data/full_id10",
        help="Directory where CSV files will be written.",
    )
    parser.add_argument(
        "--id-eleccion",
        type=int,
        default=10,
        help="Election id to export.",
    )
    parser.add_argument(
        "--limit-files",
        type=int,
        default=0,
        help="Process only the first N JSON files, useful for testing.",
    )
    parser.add_argument(
        "--progress-every",
        type=int,
        default=5000,
        help="Print progress every N files. Use 0 to disable.",
    )
    parser.add_argument(
        "--log-file",
        default="",
        help="Optional progress log file.",
    )
    return parser.parse_args()


def iter_json_files(input_dir: Path, limit_files: int) -> Iterable[Path]:
    count = 0
    for path in sorted(input_dir.rglob("*.json")):
        yield path
        count += 1
        if limit_files and count >= limit_files:
            break


def compact_json(value: Any) -> str:
    if value in (None, {}, []):
        return ""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def extra_json(row: dict[str, Any], known: set[str]) -> str:
    extra = {key: value for key, value in row.items() if key not in known}
    return compact_json(extra)


def base_acta_ref(acta: dict[str, Any]) -> dict[str, Any]:
    return {
        "acta_id": acta.get("id"),
        "acta_idMesa": acta.get("idMesa"),
        "acta_codigoMesa": acta.get("codigoMesa"),
        "acta_idEleccion": acta.get("idEleccion"),
    }


def acta_row(acta: dict[str, Any]) -> dict[str, Any]:
    known = set(ACTA_FIELDS) | {"detalle", "lineaTiempo"}
    row = {field: acta.get(field) for field in ACTA_FIELDS if field != "acta_extra_json"}
    row["acta_extra_json"] = extra_json(acta, known)
    return row


def detalle_row(
    acta: dict[str, Any], detalle: dict[str, Any], detalle_index: int
) -> dict[str, Any]:
    known = set(DETALLE_FIELDS) | {"candidato"}
    row = base_acta_ref(acta)
    row["detalle_index"] = detalle_index
    for field in DETALLE_FIELDS:
        if field not in row and field != "detalle_extra_json":
            row[field] = detalle.get(field)
    row["detalle_extra_json"] = extra_json(detalle, known)
    return row


def candidato_row(
    acta: dict[str, Any],
    detalle: dict[str, Any],
    candidato: dict[str, Any],
    detalle_index: int,
    candidato_index: int,
) -> dict[str, Any]:
    known = set(CANDIDATO_FIELDS)
    row = base_acta_ref(acta)
    row.update(
        {
            "detalle_index": detalle_index,
            "detalle_adCodigo": detalle.get("adCodigo"),
            "detalle_adDescripcion": detalle.get("adDescripcion"),
            "candidato_index": candidato_index,
        }
    )
    for field in CANDIDATO_FIELDS:
        if field not in row and field != "candidato_extra_json":
            row[field] = candidato.get(field)
    row["candidato_extra_json"] = extra_json(candidato, known)
    return row


def linea_tiempo_row(
    acta: dict[str, Any], evento: dict[str, Any], evento_index: int
) -> dict[str, Any]:
    known = set(LINEA_TIEMPO_FIELDS)
    row = base_acta_ref(acta)
    row["lineaTiempo_index"] = evento_index
    for field in LINEA_TIEMPO_FIELDS:
        if field not in row and field != "lineaTiempo_extra_json":
            row[field] = evento.get(field)
    row["lineaTiempo_extra_json"] = extra_json(evento, known)
    return row


def log(message: str, handle: TextIO | None = None) -> None:
    if handle is not None:
        handle.write(message + "\n")
        handle.flush()
    else:
        print(message, file=sys.stderr)


def main() -> int:
    args = parse_args()
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)

    if not input_dir.exists():
        print(f"ERROR: input directory not found: {input_dir}", file=sys.stderr)
        return 2

    output_dir.mkdir(parents=True, exist_ok=True)
    log_handle = None
    if args.log_file:
        log_path = Path(args.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_handle = log_path.open("w", encoding="utf-8")

    files_seen = 0
    bad_files = 0
    actas_written = 0
    detalles_written = 0
    candidatos_written = 0
    linea_tiempo_written = 0

    try:
        with (
            (output_dir / "actas_id10_full.csv").open("w", encoding="utf-8", newline="") as actas_file,
            (output_dir / "detalles_id10_full.csv").open("w", encoding="utf-8", newline="") as detalles_file,
            (output_dir / "candidatos_id10_full.csv").open("w", encoding="utf-8", newline="") as candidatos_file,
            (output_dir / "linea_tiempo_id10_full.csv").open("w", encoding="utf-8", newline="") as linea_file,
        ):
            actas_writer = csv.DictWriter(actas_file, fieldnames=ACTA_FIELDS)
            detalles_writer = csv.DictWriter(detalles_file, fieldnames=DETALLE_FIELDS)
            candidatos_writer = csv.DictWriter(candidatos_file, fieldnames=CANDIDATO_FIELDS)
            linea_writer = csv.DictWriter(linea_file, fieldnames=LINEA_TIEMPO_FIELDS)

            actas_writer.writeheader()
            detalles_writer.writeheader()
            candidatos_writer.writeheader()
            linea_writer.writeheader()

            for path in iter_json_files(input_dir, args.limit_files):
                files_seen += 1
                try:
                    with path.open("r", encoding="utf-8") as handle:
                        payload = json.load(handle)
                except (OSError, json.JSONDecodeError) as exc:
                    bad_files += 1
                    log(f"WARN: cannot read {path}: {exc}", log_handle)
                    continue

                data = payload.get("data") if isinstance(payload, dict) else None
                if not isinstance(data, list):
                    bad_files += 1
                    continue

                for acta in data:
                    if not isinstance(acta, dict):
                        continue
                    if acta.get("idEleccion") != args.id_eleccion:
                        continue

                    actas_writer.writerow(acta_row(acta))
                    actas_written += 1

                    detalles = acta.get("detalle")
                    if isinstance(detalles, list):
                        for detalle_index, detalle in enumerate(detalles):
                            if not isinstance(detalle, dict):
                                continue
                            detalles_writer.writerow(detalle_row(acta, detalle, detalle_index))
                            detalles_written += 1

                            candidatos = detalle.get("candidato")
                            if isinstance(candidatos, list):
                                for candidato_index, candidato in enumerate(candidatos):
                                    if not isinstance(candidato, dict):
                                        continue
                                    candidatos_writer.writerow(
                                        candidato_row(
                                            acta,
                                            detalle,
                                            candidato,
                                            detalle_index,
                                            candidato_index,
                                        )
                                    )
                                    candidatos_written += 1

                    linea_tiempo = acta.get("lineaTiempo")
                    if isinstance(linea_tiempo, list):
                        for evento_index, evento in enumerate(linea_tiempo):
                            if not isinstance(evento, dict):
                                continue
                            linea_writer.writerow(linea_tiempo_row(acta, evento, evento_index))
                            linea_tiempo_written += 1

                if args.progress_every and files_seen % args.progress_every == 0:
                    log(
                        "progress "
                        f"files={files_seen} actas={actas_written} "
                        f"detalles={detalles_written} candidatos={candidatos_written} "
                        f"linea_tiempo={linea_tiempo_written} bad_files={bad_files}",
                        log_handle,
                    )
    finally:
        if log_handle is not None:
            log_handle.close()

    message = (
        "done "
        f"files={files_seen} actas={actas_written} detalles={detalles_written} "
        f"candidatos={candidatos_written} linea_tiempo={linea_tiempo_written} "
        f"bad_files={bad_files} output_dir={output_dir}"
    )
    print(message)
    if args.log_file:
        with Path(args.log_file).open("a", encoding="utf-8") as handle:
            handle.write(message + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
