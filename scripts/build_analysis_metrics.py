#!/usr/bin/env python3
"""Build analytical metrics for the dashboard.

Inputs combine:
- MapReduce outputs already converted to CSV in dashboard/data_mr
- normalized acta summaries in dashboard/data
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


SPECIAL_OPTIONS = ["VOTOS EN BLANCO", "VOTOS NULOS", "VOTOS IMPUGNADOS"]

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
    parser = argparse.ArgumentParser(description="Build regional analytical metrics.")
    parser.add_argument("--local-dir", default="dashboard/data", help="Local dashboard data directory.")
    parser.add_argument("--mr-dir", default="dashboard/data_mr", help="MapReduce dashboard data directory.")
    parser.add_argument("--output-dir", default="dashboard/data_metrics", help="Output metrics directory.")
    return parser.parse_args()


def region_from_ubigeo(id_ubigeo: object) -> str:
    prefix = str(id_ubigeo or "").strip().zfill(6)[:2]
    return REGION_BY_CODE.get(prefix, f"UBIGEO_{prefix}")


def pct(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    result = numerator / denominator.replace(0, pd.NA) * 100
    return result.fillna(0)


def safe_div(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0


def build_region_actas(local_dir: Path) -> pd.DataFrame:
    actas = pd.read_csv(local_dir / "actas_ubigeo_estado.csv", dtype={"idUbigeo": "string"})
    actas["region"] = actas["idUbigeo"].map(region_from_ubigeo)
    numeric_cols = [
        "actas",
        "totalElectoresHabiles",
        "totalVotosEmitidos",
        "totalVotosValidos",
        "totalAsistentes",
    ]
    for col in numeric_cols:
        actas[col] = pd.to_numeric(actas[col], errors="coerce").fillna(0)

    region_totals = (
        actas.groupby("region", as_index=False)
        .agg(
            actas_total=("actas", "sum"),
            electores_habiles=("totalElectoresHabiles", "sum"),
            votos_emitidos_actas=("totalVotosEmitidos", "sum"),
            votos_validos_actas=("totalVotosValidos", "sum"),
            asistentes=("totalAsistentes", "sum"),
        )
    )
    contabilizadas = (
        actas[actas["descripcionEstadoActa"].eq("Contabilizada")]
        .groupby("region", as_index=False)
        .agg(actas_contabilizadas=("actas", "sum"))
    )
    region_totals = region_totals.merge(contabilizadas, on="region", how="left")
    region_totals["actas_contabilizadas"] = region_totals["actas_contabilizadas"].fillna(0)
    region_totals["pct_actas_contabilizadas"] = pct(
        region_totals["actas_contabilizadas"], region_totals["actas_total"]
    )
    region_totals["participacion_pct"] = pct(
        region_totals["votos_emitidos_actas"], region_totals["electores_habiles"]
    )
    region_totals["pct_validos_emitidos"] = pct(
        region_totals["votos_validos_actas"], region_totals["votos_emitidos_actas"]
    )
    return region_totals


def build_region_votes(mr_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    votes = pd.read_csv(mr_dir / "votos_region_contabilizadas.csv")
    votes["votos"] = pd.to_numeric(votes["votos"], errors="coerce").fillna(0)

    totals = (
        votes.groupby("region", as_index=False)
        .agg(votos_contabilizados=("votos", "sum"))
    )

    special = votes[votes["agrupacion"].isin(SPECIAL_OPTIONS)].copy()
    special_pivot = (
        special.pivot_table(
            index="region",
            columns="agrupacion",
            values="votos",
            aggfunc="sum",
            fill_value=0,
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )
    for option in SPECIAL_OPTIONS:
        if option not in special_pivot.columns:
            special_pivot[option] = 0
    special_pivot = special_pivot.rename(
        columns={
            "VOTOS EN BLANCO": "votos_blanco",
            "VOTOS NULOS": "votos_nulos",
            "VOTOS IMPUGNADOS": "votos_impugnados",
        }
    )
    totals = totals.merge(special_pivot, on="region", how="left")
    for col in ["votos_blanco", "votos_nulos", "votos_impugnados"]:
        totals[col] = totals[col].fillna(0)
    totals["votos_especiales"] = (
        totals["votos_blanco"] + totals["votos_nulos"] + totals["votos_impugnados"]
    )
    totals["pct_especiales_emitidos"] = pct(
        totals["votos_especiales"], totals["votos_contabilizados"]
    )

    party_votes = votes[~votes["agrupacion"].isin(SPECIAL_OPTIONS)].copy()
    party_totals = (
        party_votes.groupby("region", as_index=False)
        .agg(votos_partidos=("votos", "sum"))
    )
    totals = totals.merge(party_totals, on="region", how="left")
    totals["votos_partidos"] = totals["votos_partidos"].fillna(0)

    rows = []
    for region, group in party_votes.groupby("region"):
        ordered = group.sort_values("votos", ascending=False).reset_index(drop=True)
        total = float(ordered["votos"].sum())
        top1 = ordered.iloc[0] if len(ordered) else None
        top2 = ordered.iloc[1] if len(ordered) > 1 else None
        shares = ordered["votos"] / total if total else ordered["votos"] * 0
        hhi = float((shares ** 2).sum()) if total else 0.0
        rows.append(
            {
                "region": region,
                "ganador": top1["agrupacion"] if top1 is not None else "",
                "ganador_votos": float(top1["votos"]) if top1 is not None else 0,
                "ganador_pct_partidos": safe_div(float(top1["votos"]), total) * 100 if top1 is not None else 0,
                "segundo": top2["agrupacion"] if top2 is not None else "",
                "segundo_votos": float(top2["votos"]) if top2 is not None else 0,
                "segundo_pct_partidos": safe_div(float(top2["votos"]), total) * 100 if top2 is not None else 0,
                "margen_votos": float(top1["votos"] - top2["votos"]) if top1 is not None and top2 is not None else 0,
                "margen_pp": (
                    safe_div(float(top1["votos"] - top2["votos"]), total) * 100
                    if top1 is not None and top2 is not None
                    else 0
                ),
                "hhi": hhi,
                "numero_efectivo_partidos": safe_div(1, hhi),
            }
        )
    competitiveness = pd.DataFrame(rows)

    national = (
        party_votes.groupby("agrupacion", as_index=False)
        .agg(votos_nacional=("votos", "sum"))
    )
    national_total = national["votos_nacional"].sum()
    national["share_nacional_pct"] = pct(national["votos_nacional"], pd.Series([national_total] * len(national)))
    region_party_totals = party_votes.groupby("region")["votos"].transform("sum")
    deviations = party_votes.copy()
    deviations["share_region_pct"] = pct(deviations["votos"], region_party_totals)
    deviations = deviations.merge(
        national[["agrupacion", "share_nacional_pct"]],
        on="agrupacion",
        how="left",
    )
    deviations["diff_pp"] = deviations["share_region_pct"] - deviations["share_nacional_pct"]
    deviations["abs_diff_pp"] = deviations["diff_pp"].abs()

    special_detail = votes[votes["agrupacion"].isin(SPECIAL_OPTIONS)].copy()
    special_detail = special_detail.merge(
        totals[["region", "votos_contabilizados"]],
        on="region",
        how="left",
    )
    special_detail["pct_emitidos"] = pct(
        special_detail["votos"], special_detail["votos_contabilizados"]
    )
    special_detail = special_detail.rename(columns={"agrupacion": "tipo"})

    return totals, competitiveness, deviations, special_detail


def write_outputs(
    output_dir: Path,
    metrics_region: pd.DataFrame,
    deviations: pd.DataFrame,
    special_detail: pd.DataFrame,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    metrics_region = metrics_region.sort_values("region")
    metrics_region.to_csv(output_dir / "metricas_region.csv", index=False, encoding="utf-8")

    deviations = deviations.sort_values("abs_diff_pp", ascending=False)
    deviations.to_csv(output_dir / "desviaciones_region.csv", index=False, encoding="utf-8")

    special_detail = special_detail.sort_values(["region", "tipo"])
    special_detail.to_csv(output_dir / "voto_especial_region.csv", index=False, encoding="utf-8")

    insights = {
        "menor_contabilizacion": metrics_region.sort_values("pct_actas_contabilizadas").head(5)[
            ["region", "pct_actas_contabilizadas"]
        ].to_dict("records"),
        "mayor_participacion": metrics_region.sort_values("participacion_pct", ascending=False).head(5)[
            ["region", "participacion_pct"]
        ].to_dict("records"),
        "menor_participacion": metrics_region.sort_values("participacion_pct").head(5)[
            ["region", "participacion_pct"]
        ].to_dict("records"),
        "mayor_voto_especial": metrics_region.sort_values("pct_especiales_emitidos", ascending=False).head(5)[
            ["region", "pct_especiales_emitidos"]
        ].to_dict("records"),
        "mas_competitivas": metrics_region.sort_values("margen_pp").head(5)[
            ["region", "ganador", "segundo", "margen_pp"]
        ].to_dict("records"),
        "mas_fragmentadas": metrics_region.sort_values("numero_efectivo_partidos", ascending=False).head(5)[
            ["region", "numero_efectivo_partidos"]
        ].to_dict("records"),
    }
    with (output_dir / "insights.json").open("w", encoding="utf-8") as handle:
        json.dump(insights, handle, ensure_ascii=False, indent=2)


def main() -> int:
    args = parse_args()
    local_dir = Path(args.local_dir)
    mr_dir = Path(args.mr_dir)
    output_dir = Path(args.output_dir)

    actas = build_region_actas(local_dir)
    vote_totals, competitiveness, deviations, special_detail = build_region_votes(mr_dir)
    metrics_region = (
        actas.merge(vote_totals, on="region", how="left")
        .merge(competitiveness, on="region", how="left")
        .fillna(0)
    )
    write_outputs(output_dir, metrics_region, deviations, special_detail)
    print(f"done output_dir={output_dir} regions={len(metrics_region)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
