#!/usr/bin/env python3
"""Build dashboard datasets from Hadoop MapReduce part-* outputs."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Iterable


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert MapReduce part-* outputs to dashboard CSVs.")
    parser.add_argument("--actas-dir", required=True, help="Folder with actas_por_estado part-* files.")
    parser.add_argument("--nacional-dir", required=True, help="Folder with votos nacional part-* files.")
    parser.add_argument("--ubigeo-dir", required=True, help="Folder with votos ubigeo part-* files.")
    parser.add_argument("--region-dir", default="", help="Optional folder with votos region part-* files.")
    parser.add_argument("--output-dir", default="dashboard/data_mr", help="Output dashboard data folder.")
    return parser.parse_args()


def part_files(folder: Path) -> Iterable[Path]:
    for path in sorted(folder.glob("part-*")):
        if path.is_file():
            yield path


def read_key_values(folder: Path) -> list[tuple[str, int]]:
    rows: list[tuple[str, int]] = []
    for path in part_files(folder):
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                key, value = line.rsplit("\t", 1)
                rows.append((key, int(value)))
    return rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    actas = read_key_values(Path(args.actas_dir))
    nacional = read_key_values(Path(args.nacional_dir))
    ubigeo = read_key_values(Path(args.ubigeo_dir))
    region = read_key_values(Path(args.region_dir)) if args.region_dir else []

    estado_rows = [
        {
            "codigoEstadoActa": "",
            "descripcionEstadoActa": estado,
            "actas": count,
        }
        for estado, count in sorted(actas)
    ]
    write_csv(
        output_dir / "actas_por_estado.csv",
        ["codigoEstadoActa", "descripcionEstadoActa", "actas"],
        estado_rows,
    )

    nacional_rows = [
        {"adCodigo": "", "agrupacion": agrupacion, "votos": votos}
        for agrupacion, votos in sorted(nacional, key=lambda item: item[1], reverse=True)
    ]
    write_csv(
        output_dir / "votos_nacional_contabilizadas.csv",
        ["adCodigo", "agrupacion", "votos"],
        nacional_rows,
    )

    ubigeo_rows = []
    for key, votos in sorted(ubigeo):
        id_ubigeo, agrupacion = key.split("|", 1)
        ubigeo_rows.append(
            {
                "idUbigeo": id_ubigeo,
                "adCodigo": "",
                "agrupacion": agrupacion,
                "votos": votos,
            }
        )
    write_csv(
        output_dir / "votos_ubigeo_contabilizadas.csv",
        ["idUbigeo", "adCodigo", "agrupacion", "votos"],
        ubigeo_rows,
    )

    if region:
        region_rows = []
        for key, votos in sorted(region):
            region_name, agrupacion = key.split("|", 1)
            region_rows.append(
                {
                    "region": region_name,
                    "agrupacion": agrupacion,
                    "votos": votos,
                }
            )
        write_csv(
            output_dir / "votos_region_contabilizadas.csv",
            ["region", "agrupacion", "votos"],
            region_rows,
        )

    total_actas = sum(count for _, count in actas)
    total_votos = sum(votos for _, votos in nacional)
    overview = {
        "fuente": "MapReduce AWS EMR",
        "total_actas": total_actas,
        "total_votos_contabilizados": total_votos,
        "detalle_rows_procesadas": "",
        "agrupaciones_contabilizadas": len(nacional_rows),
        "ubigeos_con_votos_contabilizados": len({row["idUbigeo"] for row in ubigeo_rows}),
        "regiones_con_votos_contabilizados": len({row["region"] for row in region_rows}) if region else 0,
    }
    with (output_dir / "overview.json").open("w", encoding="utf-8") as handle:
        json.dump(overview, handle, ensure_ascii=False, indent=2)

    print(f"done output_dir={output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
