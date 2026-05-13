#!/usr/bin/env python3
"""Rebuild dashboard MapReduce region data from MapReduce ubigeo output."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path


REGION_BY_CODE = {
    "01": "AMAZONAS",
    "02": "ANCASH",
    "03": "APURIMAC",
    "04": "AREQUIPA",
    "05": "AYACUCHO",
    "06": "CAJAMARCA",
    "07": "CUSCO",
    "08": "HUANCAVELICA",
    "09": "HUANUCO",
    "10": "ICA",
    "11": "JUNIN",
    "12": "LA LIBERTAD",
    "13": "LAMBAYEQUE",
    "14": "LIMA",
    "15": "LORETO",
    "16": "MADRE DE DIOS",
    "17": "MOQUEGUA",
    "18": "PASCO",
    "19": "PIURA",
    "20": "PUNO",
    "21": "SAN MARTIN",
    "22": "TACNA",
    "23": "TUMBES",
    "24": "CALLAO",
    "25": "UCAYALI",
    "91": "EXTERIOR_AFRICA",
    "92": "EXTERIOR_AMERICA",
    "93": "EXTERIOR_ASIA",
    "94": "EXTERIOR_EUROPA",
    "95": "EXTERIOR_OCEANIA",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate MapReduce ubigeo votes into region votes."
    )
    parser.add_argument(
        "--ubigeo-csv",
        default="dashboard/data_mr/votos_ubigeo_contabilizadas.csv",
        help="CSV generated from MapReduce ubigeo part-* outputs.",
    )
    parser.add_argument(
        "--output",
        default="dashboard/data_mr/votos_region_contabilizadas.csv",
        help="Destination regional CSV.",
    )
    return parser.parse_args()


def region_from_ubigeo(id_ubigeo: str) -> str:
    prefix = (id_ubigeo or "").strip().zfill(6)[:2]
    return REGION_BY_CODE.get(prefix, f"UBIGEO_{prefix}")


def main() -> int:
    args = parse_args()
    totals: Counter[tuple[str, str]] = Counter()
    with Path(args.ubigeo_csv).open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            region = region_from_ubigeo(row["idUbigeo"])
            agrupacion = row["agrupacion"]
            votos = int(row["votos"] or 0)
            totals[(region, agrupacion)] += votos

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["region", "agrupacion", "votos"])
        writer.writeheader()
        for (region, agrupacion), votos in sorted(totals.items()):
            writer.writerow(
                {
                    "region": region,
                    "agrupacion": agrupacion,
                    "votos": votos,
                }
            )

    print(f"done output={output_path} rows={len(totals)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
