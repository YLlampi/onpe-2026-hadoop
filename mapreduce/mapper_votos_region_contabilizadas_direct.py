#!/usr/bin/env python3
"""Mapper: votes by region and agrupacion, only contabilizadas actas."""

from __future__ import annotations

import csv
import sys


IDX_ID = 0
IDX_ID_UBIGEO = 7
IDX_CODIGO_ESTADO_ACTA = 18
IDX_AD_CODIGO = 24
IDX_AD_DESCRIPCION = 25
IDX_AD_VOTOS = 27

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


def as_int(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def region_from_ubigeo(id_ubigeo: str) -> str:
    text = (id_ubigeo or "").strip().zfill(6)
    if not text:
        return "SIN_REGION"
    return REGION_BY_CODE.get(text[:2], f"UBIGEO_{text[:2]}")


def main() -> int:
    reader = csv.reader(sys.stdin)
    for row in reader:
        if not row or row[IDX_ID] == "id":
            continue
        if len(row) <= IDX_AD_VOTOS:
            continue
        if row[IDX_CODIGO_ESTADO_ACTA] != "C":
            continue

        region = region_from_ubigeo(row[IDX_ID_UBIGEO])
        agrupacion = row[IDX_AD_DESCRIPCION] or row[IDX_AD_CODIGO] or "SIN_AGRUPACION"
        votos = as_int(row[IDX_AD_VOTOS])
        print(f"{region}|{agrupacion}\t{votos}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
