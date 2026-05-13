from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
LOCAL_DATA_DIR = BASE_DIR / "data"
MR_DATA_DIR = BASE_DIR / "data_mr"
METRICS_DIR = BASE_DIR / "data_metrics"
SPECIAL_OPTIONS = {"VOTOS EN BLANCO", "VOTOS NULOS", "VOTOS IMPUGNADOS"}
SUPPLEMENTAL_OVERVIEW_FIELDS = [
    "total_electores_habiles",
    "total_votos_emitidos",
    "total_votos_validos",
    "total_asistentes",
    "participacion_promedio_simple",
    "participacion_ponderada",
    "detalle_rows_procesadas",
]


st.set_page_config(
    page_title="ONPE 2026 - Dashboard MapReduce",
    page_icon="",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@st.cache_data(show_spinner=False)
def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"idUbigeo": "string", "adCodigo": "string"})


@st.cache_data(show_spinner=False)
def load_optional_csv(path: Path, fallback_path: Path | None = None) -> pd.DataFrame:
    if path.exists():
        return load_csv(path)
    if fallback_path is not None and fallback_path.exists():
        return load_csv(fallback_path)
    return pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_ad_code_lookup() -> dict[str, str]:
    path = LOCAL_DATA_DIR / "votos_ubigeo_contabilizadas.csv"
    if not path.exists():
        return {}

    reference = load_csv(path)
    reference["adCodigo"] = reference["adCodigo"].replace("", pd.NA)
    reference = reference.dropna(subset=["agrupacion", "adCodigo"])
    reference = reference.drop_duplicates(subset=["agrupacion"])
    return dict(zip(reference["agrupacion"], reference["adCodigo"]))


@st.cache_data(show_spinner=False)
def load_analysis_metrics(metrics_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not (metrics_dir / "metricas_region.csv").exists():
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    metricas_region = pd.read_csv(metrics_dir / "metricas_region.csv")
    desviaciones = pd.read_csv(metrics_dir / "desviaciones_region.csv")
    voto_especial = pd.read_csv(metrics_dir / "voto_especial_region.csv")

    for frame in (metricas_region, desviaciones, voto_especial):
        for column in frame.columns:
            if column not in {"region", "agrupacion", "tipo", "ganador", "segundo"}:
                converted = pd.to_numeric(frame[column], errors="coerce")
                if converted.notna().sum() > 0:
                    frame[column] = converted

    return metricas_region, desviaciones, voto_especial


def fmt_int(value: object) -> str:
    if value in ("", None):
        return "N/D"
    try:
        return f"{int(float(value)):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "N/D"


def fmt_pct(value: object) -> str:
    if value in ("", None):
        return "N/D"
    try:
        return f"{float(value):.2f}%"
    except (TypeError, ValueError):
        return "N/D"


def fill_overview_from_local(overview: dict, data_dir: Path) -> dict:
    if data_dir == LOCAL_DATA_DIR or not (LOCAL_DATA_DIR / "overview.json").exists():
        return overview

    local_overview = load_json(LOCAL_DATA_DIR / "overview.json")
    merged = dict(overview)
    for field in SUPPLEMENTAL_OVERVIEW_FIELDS:
        if merged.get(field) in ("", None):
            merged[field] = local_overview.get(field, "")
    merged["fuente_metricas_complementarias"] = "CSV local normalizado"
    return merged


def add_horizontal_bar_headroom(fig, values: pd.Series) -> None:
    max_value = pd.to_numeric(values, errors="coerce").fillna(0).max()
    if max_value > 0:
        fig.update_xaxes(range=[0, max_value * 1.18])
    fig.update_traces(cliponaxis=False)


def format_percent_column(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    copy = frame.copy()
    copy[column] = copy[column].map(fmt_pct)
    return copy


def complete_ad_codes(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty or "adCodigo" not in frame.columns or "agrupacion" not in frame.columns:
        return frame

    lookup = load_ad_code_lookup()
    if not lookup:
        return frame

    frame = frame.copy()
    missing_code = frame["adCodigo"].isna() | frame["adCodigo"].astype(str).str.strip().eq("")
    frame.loc[missing_code, "adCodigo"] = frame.loc[missing_code, "agrupacion"].map(lookup)
    frame["adCodigo"] = frame["adCodigo"].fillna("SIN_CODIGO")
    return frame


def region_from_ubigeo(id_ubigeo: object) -> str:
    prefix = str(id_ubigeo or "").strip().zfill(6)[:2]
    region_by_code = {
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
    return region_by_code.get(prefix, f"UBIGEO_{prefix}")


def normalize_columns(data_dir: Path) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    overview = fill_overview_from_local(load_json(data_dir / "overview.json"), data_dir)
    actas_estado = load_csv(data_dir / "actas_por_estado.csv")
    actas_ubigeo = load_optional_csv(
        data_dir / "actas_ubigeo_estado.csv",
        LOCAL_DATA_DIR / "actas_ubigeo_estado.csv",
    )
    votos_nacional = load_csv(data_dir / "votos_nacional_contabilizadas.csv")
    votos_ubigeo = load_csv(data_dir / "votos_ubigeo_contabilizadas.csv")
    votos_region = load_optional_csv(data_dir / "votos_region_contabilizadas.csv")

    votos_nacional = complete_ad_codes(votos_nacional)
    votos_ubigeo = complete_ad_codes(votos_ubigeo)

    for frame in (votos_nacional, votos_ubigeo):
        frame["agrupacion"] = frame["agrupacion"].fillna("SIN_AGRUPACION")
        frame["votos"] = pd.to_numeric(frame["votos"], errors="coerce").fillna(0).astype(int)

    actas_estado["actas"] = pd.to_numeric(actas_estado["actas"], errors="coerce").fillna(0)
    if not actas_ubigeo.empty:
        actas_ubigeo["region"] = actas_ubigeo["idUbigeo"].map(region_from_ubigeo)
        for column in [
            "actas",
            "totalElectoresHabiles",
            "totalVotosEmitidos",
            "totalVotosValidos",
            "totalAsistentes",
        ]:
            actas_ubigeo[column] = pd.to_numeric(actas_ubigeo[column], errors="coerce").fillna(0)

        actas_ubigeo["participacion"] = (
            actas_ubigeo["totalVotosEmitidos"] / actas_ubigeo["totalElectoresHabiles"] * 100
        ).fillna(0)

    if not votos_region.empty:
        votos_region["region"] = votos_region["region"].fillna("SIN_REGION")
        votos_region["agrupacion"] = votos_region["agrupacion"].fillna("SIN_AGRUPACION")
        votos_region["votos"] = pd.to_numeric(votos_region["votos"], errors="coerce").fillna(0).astype(int)

    return overview, actas_estado, actas_ubigeo, votos_nacional, votos_ubigeo, votos_region


st.title("ONPE 2026 - Dashboard Hadoop MapReduce")

with st.sidebar:
    data_sources = {"Local CSV resumido": LOCAL_DATA_DIR}
    if (MR_DATA_DIR / "overview.json").exists():
        data_sources = {"MapReduce AWS": MR_DATA_DIR, **data_sources}
    source_name = st.selectbox("Fuente de datos", list(data_sources.keys()))
    active_data_dir = data_sources[source_name]

overview, actas_estado, actas_ubigeo, votos_nacional, votos_ubigeo, votos_region = normalize_columns(active_data_dir)
metricas_region, desviaciones_region, voto_especial_region = load_analysis_metrics(METRICS_DIR)
analysis_available = not metricas_region.empty

with st.sidebar:
    st.caption(f"Fuente activa: {source_name}")
    st.header("Filtros")
    include_special = st.checkbox("Incluir blancos, nulos e impugnados", value=True)
    top_n = st.slider("Top nacional", min_value=5, max_value=25, value=12, step=1)
    ubigeos = sorted(votos_ubigeo["idUbigeo"].dropna().astype(str).unique())
    selected_ubigeo = st.selectbox("idUbigeo", ubigeos, index=0)

filtered_nacional = votos_nacional.copy()
filtered_ubigeo = votos_ubigeo.copy()
if not include_special:
    filtered_nacional = filtered_nacional[
        ~filtered_nacional["agrupacion"].isin(SPECIAL_OPTIONS)
    ]
    filtered_ubigeo = filtered_ubigeo[~filtered_ubigeo["agrupacion"].isin(SPECIAL_OPTIONS)]

contabilizadas = actas_estado.loc[
    actas_estado["descripcionEstadoActa"].eq("Contabilizada"), "actas"
].sum()
total_actas_estado = actas_estado["actas"].sum()
pct_contabilizadas = (
    contabilizadas / total_actas_estado * 100 if total_actas_estado else 0
)

metric_cols = st.columns(6)
metric_cols[0].metric("Actas", fmt_int(overview["total_actas"]))
metric_cols[1].metric(
    "Votos contabilizados",
    fmt_int(overview.get("total_votos_contabilizados", overview.get("total_votos_emitidos", ""))),
)
metric_cols[2].metric("Votos validos", fmt_int(overview.get("total_votos_validos", "")))
metric_cols[3].metric("Electores habiles", fmt_int(overview.get("total_electores_habiles", "")))
metric_cols[4].metric("Participacion", fmt_pct(overview.get("participacion_ponderada", 0)))
metric_cols[5].metric(
    "Actas contabilizadas",
    fmt_int(contabilizadas),
    fmt_pct(pct_contabilizadas),
    delta_color="off",
)

if source_name == "MapReduce AWS":
    st.caption(
        "Fuente MapReduce AWS: rankings y conteos provienen de salidas part-*; "
        "electores, votos validos y participacion se complementan desde actas_id10_full.csv."
    )

tab_labels = ["Resumen", "Nacional", "Ubigeo"]
if not votos_region.empty:
    tab_labels.append("Region")
if analysis_available:
    tab_labels.append("Analisis Regional")
tab_labels.append("Actas")
tabs = st.tabs(tab_labels)
tab_by_name = dict(zip(tab_labels, tabs))
tab_resumen = tab_by_name["Resumen"]
tab_nacional = tab_by_name["Nacional"]
tab_ubigeo = tab_by_name["Ubigeo"]
tab_region = tab_by_name.get("Region")
tab_analysis = tab_by_name.get("Analisis Regional")
tab_actas = tab_by_name["Actas"]

with tab_resumen:
    left, right = st.columns([1, 1])

    with left:
        estado_fig = px.bar(
            actas_estado.sort_values("actas", ascending=True),
            x="actas",
            y="descripcionEstadoActa",
            orientation="h",
            text="actas",
            labels={"actas": "Actas", "descripcionEstadoActa": "Estado"},
            color="descripcionEstadoActa",
            color_discrete_sequence=["#2563eb", "#f97316", "#64748b"],
        )
        estado_fig.update_layout(showlegend=False, height=330, margin=dict(l=10, r=80, t=25, b=10))
        estado_fig.update_traces(texttemplate="%{text:,}", textposition="outside")
        add_horizontal_bar_headroom(estado_fig, actas_estado["actas"])
        st.subheader("Actas Por Estado")
        st.plotly_chart(estado_fig, use_container_width=True)

    with right:
        top_summary = filtered_nacional.nlargest(8, "votos").sort_values("votos")
        top_fig = px.bar(
            top_summary,
            x="votos",
            y="agrupacion",
            orientation="h",
            text="votos",
            labels={"votos": "Votos", "agrupacion": "Agrupacion"},
            color="votos",
            color_continuous_scale=["#dbeafe", "#2563eb"],
        )
        top_fig.update_layout(
            coloraxis_showscale=False,
            height=330,
            margin=dict(l=10, r=90, t=25, b=10),
        )
        top_fig.update_traces(texttemplate="%{text:,}", textposition="outside")
        add_horizontal_bar_headroom(top_fig, top_summary["votos"])
        st.subheader("Top Nacional")
        st.plotly_chart(top_fig, use_container_width=True)

    st.subheader("Resumen De Datos Procesados")
    st.dataframe(
        pd.DataFrame(
            [
                {"Indicador": "Filas detalle procesadas", "Valor": fmt_int(overview["detalle_rows_procesadas"])},
                {"Indicador": "Agrupaciones contabilizadas", "Valor": fmt_int(overview["agrupaciones_contabilizadas"])},
                {"Indicador": "Ubigeos con votos contabilizados", "Valor": fmt_int(overview["ubigeos_con_votos_contabilizados"])},
                {"Indicador": "Regiones con votos contabilizados", "Valor": fmt_int(overview.get("regiones_con_votos_contabilizados", 0))},
                {"Indicador": "Participacion promedio simple", "Valor": fmt_pct(overview.get("participacion_promedio_simple", 0))},
                {"Indicador": "Metricas complementarias", "Valor": overview.get("fuente_metricas_complementarias", "Misma fuente")},
            ]
        ),
        hide_index=True,
        use_container_width=True,
    )

with tab_nacional:
    ranking = filtered_nacional.nlargest(top_n, "votos").sort_values("votos")
    fig = px.bar(
        ranking,
        x="votos",
        y="agrupacion",
        orientation="h",
        text="votos",
        labels={"votos": "Votos", "agrupacion": "Agrupacion"},
        color="votos",
        color_continuous_scale=["#e0f2fe", "#0369a1"],
    )
    fig.update_layout(coloraxis_showscale=False, height=620, margin=dict(l=10, r=100, t=20, b=10))
    fig.update_traces(texttemplate="%{text:,}", textposition="outside")
    add_horizontal_bar_headroom(fig, ranking["votos"])
    st.subheader("Ranking Nacional De Votos")
    st.plotly_chart(fig, use_container_width=True)

    nacional_table = filtered_nacional.sort_values("votos", ascending=False).copy()
    nacional_table["votos"] = nacional_table["votos"].map(fmt_int)
    st.dataframe(nacional_table, hide_index=True, use_container_width=True)

with tab_ubigeo:
    ubigeo_votes = filtered_ubigeo[filtered_ubigeo["idUbigeo"].astype(str) == selected_ubigeo]
    ubigeo_votes = ubigeo_votes.sort_values("votos", ascending=False)
    ubigeo_actas = actas_ubigeo[actas_ubigeo["idUbigeo"].astype(str) == selected_ubigeo]

    ub_cols = st.columns(4)
    ub_cols[0].metric("idUbigeo", selected_ubigeo)
    ub_cols[1].metric("Actas", fmt_int(ubigeo_actas["actas"].sum()))
    ub_cols[2].metric("Votos emitidos", fmt_int(ubigeo_actas["totalVotosEmitidos"].sum()))
    electores_ubigeo = ubigeo_actas["totalElectoresHabiles"].sum()
    emitidos_ubigeo = ubigeo_actas["totalVotosEmitidos"].sum()
    ub_cols[3].metric(
        "Participacion",
        fmt_pct((emitidos_ubigeo / electores_ubigeo * 100) if electores_ubigeo else 0),
    )

    ubigeo_fig = px.bar(
        ubigeo_votes.head(15).sort_values("votos"),
        x="votos",
        y="agrupacion",
        orientation="h",
        text="votos",
        labels={"votos": "Votos", "agrupacion": "Agrupacion"},
        color="votos",
        color_continuous_scale=["#dcfce7", "#16a34a"],
    )
    ubigeo_fig.update_layout(
        coloraxis_showscale=False,
        height=560,
        margin=dict(l=10, r=100, t=20, b=10),
    )
    ubigeo_fig.update_traces(texttemplate="%{text:,}", textposition="outside")
    add_horizontal_bar_headroom(ubigeo_fig, ubigeo_votes.head(15)["votos"])
    st.subheader("Votos Por Agrupacion En idUbigeo")
    st.plotly_chart(ubigeo_fig, use_container_width=True)

    table = ubigeo_votes[["idUbigeo", "adCodigo", "agrupacion", "votos"]].copy()
    table["votos"] = table["votos"].map(fmt_int)
    st.dataframe(table, hide_index=True, use_container_width=True)

if tab_region is not None:
    with tab_region:
        regiones = sorted(votos_region["region"].dropna().astype(str).unique())
        selected_region = st.selectbox("Region", regiones)
        region_votes = votos_region[votos_region["region"] == selected_region].sort_values(
            "votos", ascending=False
        )
        region_actas = actas_ubigeo[actas_ubigeo["region"] == selected_region]
        region_total_actas = region_actas["actas"].sum()
        region_contabilizadas = region_actas.loc[
            region_actas["descripcionEstadoActa"].eq("Contabilizada"), "actas"
        ].sum()
        region_pct_contabilizadas = (
            region_contabilizadas / region_total_actas * 100 if region_total_actas else 0
        )

        reg_cols = st.columns(4)
        reg_cols[0].metric("Actas region", fmt_int(region_total_actas))
        reg_cols[1].metric("Contabilizadas", fmt_int(region_contabilizadas))
        reg_cols[2].metric("% contabilizadas", fmt_pct(region_pct_contabilizadas))
        reg_cols[3].metric("Votos contabilizados", fmt_int(region_votes["votos"].sum()))

        region_fig = px.bar(
            region_votes.head(15).sort_values("votos"),
            x="votos",
            y="agrupacion",
            orientation="h",
            text="votos",
            labels={"votos": "Votos", "agrupacion": "Agrupacion"},
            color="votos",
            color_continuous_scale=["#fef3c7", "#d97706"],
        )
        region_fig.update_layout(
            coloraxis_showscale=False,
            height=560,
            margin=dict(l=10, r=100, t=20, b=10),
        )
        region_fig.update_traces(texttemplate="%{text:,}", textposition="outside")
        add_horizontal_bar_headroom(region_fig, region_votes.head(15)["votos"])
        st.subheader("Votos Por Agrupacion En Region")
        st.plotly_chart(region_fig, use_container_width=True)

        table = region_votes[["region", "agrupacion", "votos"]].copy()
        table["votos"] = table["votos"].map(fmt_int)
        st.dataframe(table, hide_index=True, use_container_width=True)

if tab_analysis is not None:
    with tab_analysis:
        st.subheader("Lecturas Regionales Para Investigar")
        st.caption(
            "Estas metricas combinan resultados MapReduce con el resumen de actas para detectar zonas atipicas, "
            "competitividad y patrones que no se ven en el ranking nacional."
        )

        kpi_cols = st.columns(4)
        lowest_count = metricas_region.sort_values("pct_actas_contabilizadas").iloc[0]
        highest_special = metricas_region.sort_values("pct_especiales_emitidos", ascending=False).iloc[0]
        tightest = metricas_region.sort_values("margen_pp").iloc[0]
        most_fragmented = metricas_region.sort_values("numero_efectivo_partidos", ascending=False).iloc[0]
        kpi_cols[0].metric(
            "Menor conteo",
            lowest_count["region"],
            fmt_pct(lowest_count["pct_actas_contabilizadas"]),
        )
        kpi_cols[1].metric(
            "Mas voto especial",
            highest_special["region"],
            fmt_pct(highest_special["pct_especiales_emitidos"]),
        )
        kpi_cols[2].metric(
            "Mas competitiva",
            tightest["region"],
            fmt_pct(tightest["margen_pp"]),
        )
        kpi_cols[3].metric(
            "Mas fragmentada",
            most_fragmented["region"],
            f"ENP {most_fragmented['numero_efectivo_partidos']:.2f}",
        )

        analysis_tabs = st.tabs(
            [
                "Calidad",
                "Participacion",
                "Voto Especial",
                "Competitividad",
                "Fragmentacion",
                "Desviaciones",
            ]
        )

        with analysis_tabs[0]:
            quality = metricas_region.sort_values("pct_actas_contabilizadas").head(12)
            quality_fig = px.bar(
                quality.sort_values("pct_actas_contabilizadas", ascending=False),
                x="pct_actas_contabilizadas",
                y="region",
                orientation="h",
                text="pct_actas_contabilizadas",
                labels={"pct_actas_contabilizadas": "% contabilizadas", "region": "Region"},
                color="pct_actas_contabilizadas",
                color_continuous_scale=["#ef4444", "#f59e0b", "#16a34a"],
            )
            quality_fig.update_layout(
                coloraxis_showscale=False,
                height=500,
                margin=dict(l=10, r=80, t=20, b=10),
            )
            quality_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
            quality_fig.update_xaxes(range=[80, 100])
            st.plotly_chart(quality_fig, use_container_width=True)
            st.dataframe(
                format_percent_column(
                    quality[
                        [
                            "region",
                            "actas_total",
                            "actas_contabilizadas",
                            "pct_actas_contabilizadas",
                        ]
                    ],
                    "pct_actas_contabilizadas",
                ),
                hide_index=True,
                use_container_width=True,
            )

        with analysis_tabs[1]:
            part_left, part_right = st.columns(2)
            highest_part = metricas_region.sort_values("participacion_pct", ascending=False).head(10)
            lowest_part = metricas_region.sort_values("participacion_pct").head(10)

            with part_left:
                high_fig = px.bar(
                    highest_part.sort_values("participacion_pct"),
                    x="participacion_pct",
                    y="region",
                    orientation="h",
                    text="participacion_pct",
                    labels={"participacion_pct": "% participacion", "region": "Region"},
                    color="participacion_pct",
                    color_continuous_scale=["#dbeafe", "#2563eb"],
                )
                high_fig.update_layout(
                    coloraxis_showscale=False,
                    height=430,
                    margin=dict(l=10, r=80, t=20, b=10),
                )
                high_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
                add_horizontal_bar_headroom(high_fig, highest_part["participacion_pct"])
                st.markdown("**Mayor participacion**")
                st.plotly_chart(high_fig, use_container_width=True)

            with part_right:
                low_fig = px.bar(
                    lowest_part.sort_values("participacion_pct", ascending=False),
                    x="participacion_pct",
                    y="region",
                    orientation="h",
                    text="participacion_pct",
                    labels={"participacion_pct": "% participacion", "region": "Region"},
                    color="participacion_pct",
                    color_continuous_scale=["#fee2e2", "#ef4444"],
                )
                low_fig.update_layout(
                    coloraxis_showscale=False,
                    height=430,
                    margin=dict(l=10, r=80, t=20, b=10),
                )
                low_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
                add_horizontal_bar_headroom(low_fig, lowest_part["participacion_pct"])
                st.markdown("**Menor participacion**")
                st.plotly_chart(low_fig, use_container_width=True)

            scatter_fig = px.scatter(
                metricas_region,
                x="pct_actas_contabilizadas",
                y="participacion_pct",
                size="actas_total",
                color="pct_especiales_emitidos",
                hover_name="region",
                labels={
                    "pct_actas_contabilizadas": "% actas contabilizadas",
                    "participacion_pct": "% participacion",
                    "pct_especiales_emitidos": "% voto blanco/nulo/impugnado",
                    "actas_total": "Actas",
                },
                color_continuous_scale=["#dcfce7", "#facc15", "#ef4444"],
            )
            scatter_fig.update_layout(height=520, margin=dict(l=10, r=10, t=20, b=10))
            st.markdown("**Relacion entre avance de conteo, participacion y voto especial**")
            st.plotly_chart(scatter_fig, use_container_width=True)

        with analysis_tabs[2]:
            special_rank = metricas_region.sort_values("pct_especiales_emitidos", ascending=False).head(15)
            special_fig = px.bar(
                special_rank.sort_values("pct_especiales_emitidos"),
                x="pct_especiales_emitidos",
                y="region",
                orientation="h",
                text="pct_especiales_emitidos",
                labels={"pct_especiales_emitidos": "% voto especial", "region": "Region"},
                color="pct_especiales_emitidos",
                color_continuous_scale=["#fef3c7", "#f97316"],
            )
            special_fig.update_layout(
                coloraxis_showscale=False,
                height=560,
                margin=dict(l=10, r=90, t=20, b=10),
            )
            special_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
            add_horizontal_bar_headroom(special_fig, special_rank["pct_especiales_emitidos"])
            st.plotly_chart(special_fig, use_container_width=True)

            special_regions = special_rank["region"].tolist()
            special_detail = voto_especial_region[
                voto_especial_region["region"].isin(special_regions)
            ]
            detail_fig = px.bar(
                special_detail,
                x="region",
                y="votos",
                color="tipo",
                labels={"region": "Region", "votos": "Votos", "tipo": "Tipo"},
                color_discrete_sequence=["#fbbf24", "#ef4444", "#6366f1"],
            )
            detail_fig.update_layout(height=430, margin=dict(l=10, r=10, t=20, b=10))
            st.markdown("**Composicion: blanco, nulo e impugnado**")
            st.plotly_chart(detail_fig, use_container_width=True)

        with analysis_tabs[3]:
            competitive = metricas_region.sort_values("margen_pp").head(15)
            margin_fig = px.bar(
                competitive.sort_values("margen_pp", ascending=False),
                x="margen_pp",
                y="region",
                orientation="h",
                text="margen_pp",
                labels={"margen_pp": "Margen ganador vs segundo (pp)", "region": "Region"},
                color="margen_pp",
                color_continuous_scale=["#22c55e", "#facc15", "#ef4444"],
            )
            margin_fig.update_layout(
                coloraxis_showscale=False,
                height=560,
                margin=dict(l=10, r=90, t=20, b=10),
            )
            margin_fig.update_traces(texttemplate="%{text:.2f} pp", textposition="outside")
            add_horizontal_bar_headroom(margin_fig, competitive["margen_pp"])
            st.plotly_chart(margin_fig, use_container_width=True)

            comp_table = competitive[
                ["region", "ganador", "ganador_votos", "segundo", "segundo_votos", "margen_pp"]
            ].copy()
            comp_table["ganador_votos"] = comp_table["ganador_votos"].map(fmt_int)
            comp_table["segundo_votos"] = comp_table["segundo_votos"].map(fmt_int)
            comp_table["margen_pp"] = comp_table["margen_pp"].map(fmt_pct)
            st.dataframe(comp_table, hide_index=True, use_container_width=True)

        with analysis_tabs[4]:
            frag_left, frag_right = st.columns(2)
            fragmented = metricas_region.sort_values("numero_efectivo_partidos", ascending=False).head(12)
            concentrated = metricas_region.sort_values("hhi", ascending=False).head(12)

            with frag_left:
                enp_fig = px.bar(
                    fragmented.sort_values("numero_efectivo_partidos"),
                    x="numero_efectivo_partidos",
                    y="region",
                    orientation="h",
                    text="numero_efectivo_partidos",
                    labels={"numero_efectivo_partidos": "Numero efectivo de partidos", "region": "Region"},
                    color="numero_efectivo_partidos",
                    color_continuous_scale=["#e0f2fe", "#0284c7"],
                )
                enp_fig.update_layout(
                    coloraxis_showscale=False,
                    height=500,
                    margin=dict(l=10, r=80, t=20, b=10),
                )
                enp_fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
                add_horizontal_bar_headroom(enp_fig, fragmented["numero_efectivo_partidos"])
                st.markdown("**Voto mas fragmentado**")
                st.plotly_chart(enp_fig, use_container_width=True)

            with frag_right:
                hhi_fig = px.bar(
                    concentrated.sort_values("hhi"),
                    x="hhi",
                    y="region",
                    orientation="h",
                    text="hhi",
                    labels={"hhi": "HHI", "region": "Region"},
                    color="hhi",
                    color_continuous_scale=["#fef3c7", "#b45309"],
                )
                hhi_fig.update_layout(
                    coloraxis_showscale=False,
                    height=500,
                    margin=dict(l=10, r=80, t=20, b=10),
                )
                hhi_fig.update_traces(texttemplate="%{text:.3f}", textposition="outside")
                add_horizontal_bar_headroom(hhi_fig, concentrated["hhi"])
                st.markdown("**Voto mas concentrado**")
                st.plotly_chart(hhi_fig, use_container_width=True)

        with analysis_tabs[5]:
            min_diff = st.slider("Diferencia minima contra promedio nacional (pp)", 5, 35, 8)
            dev = desviaciones_region[desviaciones_region["abs_diff_pp"] >= min_diff].copy()
            dev = dev.sort_values("abs_diff_pp", ascending=False).head(25)
            dev["region_partido"] = dev["region"] + " | " + dev["agrupacion"]
            dev_fig = px.bar(
                dev.sort_values("diff_pp"),
                x="diff_pp",
                y="region_partido",
                orientation="h",
                text="diff_pp",
                labels={
                    "diff_pp": "Diferencia vs nacional (pp)",
                    "region_partido": "Region | Agrupacion",
                },
                color="diff_pp",
                color_continuous_scale=["#2563eb", "#f8fafc", "#dc2626"],
                color_continuous_midpoint=0,
            )
            dev_fig.update_layout(
                coloraxis_showscale=False,
                height=720,
                margin=dict(l=10, r=90, t=20, b=10),
            )
            dev_fig.update_traces(texttemplate="%{text:.2f} pp", textposition="outside")
            st.plotly_chart(dev_fig, use_container_width=True)

            dev_table = dev[
                [
                    "region",
                    "agrupacion",
                    "share_region_pct",
                    "share_nacional_pct",
                    "diff_pp",
                ]
            ].copy()
            for col in ["share_region_pct", "share_nacional_pct", "diff_pp"]:
                dev_table[col] = dev_table[col].map(lambda value: f"{value:.2f}")
            st.dataframe(dev_table, hide_index=True, use_container_width=True)

with tab_actas:
    totals_by_ubigeo = (
        actas_ubigeo.groupby("idUbigeo", as_index=False)
        .agg(
            actas=("actas", "sum"),
            totalElectoresHabiles=("totalElectoresHabiles", "sum"),
            totalVotosEmitidos=("totalVotosEmitidos", "sum"),
            totalVotosValidos=("totalVotosValidos", "sum"),
            totalAsistentes=("totalAsistentes", "sum"),
        )
        .sort_values("actas", ascending=False)
    )
    totals_by_ubigeo["participacion"] = (
        totals_by_ubigeo["totalVotosEmitidos"]
        / totals_by_ubigeo["totalElectoresHabiles"]
        * 100
    ).fillna(0)

    actas_fig = px.scatter(
        totals_by_ubigeo,
        x="totalElectoresHabiles",
        y="totalVotosEmitidos",
        size="actas",
        hover_name="idUbigeo",
        hover_data={
            "participacion": ":.2f",
            "actas": True,
            "totalElectoresHabiles": True,
            "totalVotosEmitidos": True,
        },
        labels={
            "totalElectoresHabiles": "Electores habiles",
            "totalVotosEmitidos": "Votos emitidos",
            "actas": "Actas",
        },
        color="participacion",
        color_continuous_scale=["#fee2e2", "#f59e0b", "#15803d"],
    )
    actas_fig.update_layout(height=560, margin=dict(l=10, r=10, t=20, b=10))
    st.subheader("Participacion Por idUbigeo")
    st.plotly_chart(actas_fig, use_container_width=True)

    table = totals_by_ubigeo.copy()
    for column in [
        "actas",
        "totalElectoresHabiles",
        "totalVotosEmitidos",
        "totalVotosValidos",
        "totalAsistentes",
    ]:
        table[column] = table[column].map(fmt_int)
    table["participacion"] = table["participacion"].map(fmt_pct)
    st.dataframe(table, hide_index=True, use_container_width=True)
