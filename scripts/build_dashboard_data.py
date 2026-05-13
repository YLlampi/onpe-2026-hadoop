#!/usr/bin/env python3
"""Build small CSV/JSON files consumed by the Streamlit dashboard.

The raw/full CSVs are intentionally preserved. This script creates aggregated
tables for visualization so the dashboard opens quickly.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build dashboard summary datasets.")
    parser.add_argument(
        "--actas",
        default="data/full_id10/actas_id10_full.csv",
        help="Path to actas_id10_full.csv.",
    )
    parser.add_argument(
        "--votos",
        default="data/full_id10/votos_detalle_id10_full.csv",
        help="Path to votos_detalle_id10_full.csv.",
    )
    parser.add_argument(
        "--output-dir",
        default="dashboard/data",
        help="Directory where dashboard datasets will be written.",
    )
    parser.add_argument(
        "--progress-every",
        type=int,
        default=500000,
        help="Print progress every N vote rows.",
    )
    return parser.parse_args()


def as_int(value: Any) -> int:
    if value in (None, ""):
        return 0
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def as_float(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def write_counter(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_from_actas(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    estado_counts: Counter[tuple[str, str]] = Counter()
    ubigeo_estado: dict[tuple[str, str, str], dict[str, Any]] = {}

    totals = {
        "total_actas": 0,
        "total_electores_habiles": 0,
        "total_votos_emitidos": 0,
        "total_votos_validos": 0,
        "total_asistentes": 0,
        "participacion_promedio_simple": 0.0,
    }

    participacion_sum = 0.0
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            totals["total_actas"] += 1
            estado_codigo = row.get("codigoEstadoActa", "") or "SIN_CODIGO"
            estado_desc = row.get("descripcionEstadoActa", "") or "SIN_ESTADO"
            id_ubigeo = row.get("idUbigeo", "") or "SIN_UBIGEO"

            electores = as_int(row.get("totalElectoresHabiles"))
            emitidos = as_int(row.get("totalVotosEmitidos"))
            validos = as_int(row.get("totalVotosValidos"))
            asistentes = as_int(row.get("totalAsistentes"))
            participacion = as_float(row.get("porcentajeParticipacionCiudadana"))

            totals["total_electores_habiles"] += electores
            totals["total_votos_emitidos"] += emitidos
            totals["total_votos_validos"] += validos
            totals["total_asistentes"] += asistentes
            participacion_sum += participacion

            estado_counts[(estado_codigo, estado_desc)] += 1

            key = (id_ubigeo, estado_codigo, estado_desc)
            target = ubigeo_estado.setdefault(
                key,
                {
                    "idUbigeo": id_ubigeo,
                    "codigoEstadoActa": estado_codigo,
                    "descripcionEstadoActa": estado_desc,
                    "actas": 0,
                    "totalElectoresHabiles": 0,
                    "totalVotosEmitidos": 0,
                    "totalVotosValidos": 0,
                    "totalAsistentes": 0,
                },
            )
            target["actas"] += 1
            target["totalElectoresHabiles"] += electores
            target["totalVotosEmitidos"] += emitidos
            target["totalVotosValidos"] += validos
            target["totalAsistentes"] += asistentes

    if totals["total_actas"]:
        totals["participacion_promedio_simple"] = participacion_sum / totals["total_actas"]
    if totals["total_electores_habiles"]:
        totals["participacion_ponderada"] = (
            totals["total_votos_emitidos"] / totals["total_electores_habiles"] * 100
        )
    else:
        totals["participacion_ponderada"] = 0.0

    return totals, {
        "estado_counts": estado_counts,
        "ubigeo_estado": ubigeo_estado,
    }


def build_from_votes(path: Path, progress_every: int) -> dict[str, Any]:
    nacional: Counter[tuple[str, str]] = Counter()
    ubigeo: Counter[tuple[str, str, str]] = Counter()
    estado: Counter[tuple[str, str, str, str]] = Counter()
    rows_seen = 0

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows_seen += 1
            if row.get("codigoEstadoActa") != "C":
                continue

            codigo = row.get("adCodigo", "") or "SIN_CODIGO"
            agrupacion = row.get("adDescripcion", "") or "SIN_AGRUPACION"
            votos = as_int(row.get("adVotos"))
            id_ubigeo = row.get("idUbigeo", "") or "SIN_UBIGEO"
            estado_codigo = row.get("codigoEstadoActa", "") or "SIN_CODIGO"
            estado_desc = row.get("descripcionEstadoActa", "") or "SIN_ESTADO"

            nacional[(codigo, agrupacion)] += votos
            ubigeo[(id_ubigeo, codigo, agrupacion)] += votos
            estado[(estado_codigo, estado_desc, codigo, agrupacion)] += votos

            if progress_every and rows_seen % progress_every == 0:
                print(f"progress vote_rows={rows_seen}")

    return {
        "nacional": nacional,
        "ubigeo": ubigeo,
        "estado": estado,
        "votos_rows": rows_seen,
    }


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    totals, acta_aggs = build_from_actas(Path(args.actas))
    vote_aggs = build_from_votes(Path(args.votos), args.progress_every)

    estado_rows = [
        {
            "codigoEstadoActa": codigo,
            "descripcionEstadoActa": desc,
            "actas": count,
        }
        for (codigo, desc), count in sorted(acta_aggs["estado_counts"].items())
    ]
    write_counter(
        output_dir / "actas_por_estado.csv",
        ["codigoEstadoActa", "descripcionEstadoActa", "actas"],
        estado_rows,
    )

    ubigeo_estado_rows = sorted(
        acta_aggs["ubigeo_estado"].values(),
        key=lambda item: (item["idUbigeo"], item["codigoEstadoActa"]),
    )
    write_counter(
        output_dir / "actas_ubigeo_estado.csv",
        [
            "idUbigeo",
            "codigoEstadoActa",
            "descripcionEstadoActa",
            "actas",
            "totalElectoresHabiles",
            "totalVotosEmitidos",
            "totalVotosValidos",
            "totalAsistentes",
        ],
        ubigeo_estado_rows,
    )

    nacional_rows = [
        {"adCodigo": codigo, "agrupacion": agrupacion, "votos": votos}
        for (codigo, agrupacion), votos in vote_aggs["nacional"].most_common()
    ]
    write_counter(
        output_dir / "votos_nacional_contabilizadas.csv",
        ["adCodigo", "agrupacion", "votos"],
        nacional_rows,
    )

    ubigeo_rows = [
        {
            "idUbigeo": id_ubigeo,
            "adCodigo": codigo,
            "agrupacion": agrupacion,
            "votos": votos,
        }
        for (id_ubigeo, codigo, agrupacion), votos in sorted(vote_aggs["ubigeo"].items())
    ]
    write_counter(
        output_dir / "votos_ubigeo_contabilizadas.csv",
        ["idUbigeo", "adCodigo", "agrupacion", "votos"],
        ubigeo_rows,
    )

    estado_votos_rows = [
        {
            "codigoEstadoActa": estado_codigo,
            "descripcionEstadoActa": estado_desc,
            "adCodigo": codigo,
            "agrupacion": agrupacion,
            "votos": votos,
        }
        for (estado_codigo, estado_desc, codigo, agrupacion), votos in sorted(
            vote_aggs["estado"].items()
        )
    ]
    write_counter(
        output_dir / "votos_estado_contabilizadas.csv",
        ["codigoEstadoActa", "descripcionEstadoActa", "adCodigo", "agrupacion", "votos"],
        estado_votos_rows,
    )

    totals["detalle_rows_procesadas"] = vote_aggs["votos_rows"]
    totals["agrupaciones_contabilizadas"] = len(nacional_rows)
    totals["ubigeos_con_votos_contabilizados"] = len(
        {row["idUbigeo"] for row in ubigeo_rows}
    )

    with (output_dir / "overview.json").open("w", encoding="utf-8") as handle:
        json.dump(totals, handle, ensure_ascii=False, indent=2)

    print(f"done output_dir={output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
