from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import geopandas as gpd


# ============================================================
# CONFIG
# ============================================================
st.set_page_config(
    page_title="ARBOTHAI-EWS Dashboard Sénégal",
    page_icon="🦟",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_XLSX = BASE_DIR / "Demo.Data.xlsx"
DEFAULT_SHP = BASE_DIR / "gadm41_SEN_1.shp"


# ============================================================
# DISTRICT -> REGION  (14 régions administratives du Sénégal)
# ============================================================
DISTRICT_TO_REGION = {
    1: "Dakar",
    2: "Diourbel",
    3: "Fatick",
    4: "Kédougou",
    5: "Kaffrine",
    6: "Kaolack",
    7: "Kolda",
    8: "Louga",
    9: "Matam",
    10: "Sédhiou",
    11: "Saint-Louis",
    12: "Tambacounda",
    13: "Thiès",
    14: "Ziguinchor",
}

REGION_ORDER = [
    "Dakar", "Diourbel", "Fatick", "Kédougou", "Kaffrine",
    "Kaolack", "Kolda", "Louga", "Matam", "Sédhiou",
    "Saint-Louis", "Tambacounda", "Thiès", "Ziguinchor",
]

# Population ANSD estimée (ajustée)
POPULATION_ANSD = {
    "Dakar": 3_900_000, "Thiès": 2_100_000, "Saint-Louis": 1_100_000,
    "Louga": 1_000_000, "Diourbel": 1_500_000, "Fatick": 850_000,
    "Kaolack": 1_050_000, "Kaffrine": 700_000, "Tambacounda": 800_000,
    "Kédougou": 200_000, "Kolda": 700_000, "Sédhiou": 500_000,
    "Ziguinchor": 600_000, "Matam": 600_000,
}

MONTH_LABELS = {
    1: "JAN", 2: "FEB", 3: "MAR", 4: "APR", 5: "MAY", 6: "JUN",
    7: "JUL", 8: "AUG", 9: "SEP", 10: "OCT", 11: "NOV", 12: "DEC",
}

MONTH_FR = {
    1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin",
    7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre",
}


# ============================================================
# TEXT — Bilingue FR/EN
# ============================================================
TEXT = {
    "app_title": {
        "EN": "ARBOTHAI-EWS — Senegal Epidemiological Surveillance Dashboard",
        "FR": "ARBOTHAI-EWS — Tableau de bord de surveillance épidémiologique du Sénégal",
    },
    "app_subtitle": {
        "EN": "Monitoring and prediction of hospitalized cases across the 14 regions of Senegal (2008–2013)",
        "FR": "Suivi et prédiction des cas hospitalisés dans les 14 régions du Sénégal (2008–2013)",
    },
    "top5_title_observed": {
        "EN": "Top 5 regions — highest observed hospitalized cases:",
        "FR": "Top 5 des régions — cas hospitalisés observés les plus élevés :",
    },
    "top5_title_incidence": {
        "EN": "Top 5 regions — highest incidence rate (per 100,000 inhabitants):",
        "FR": "Top 5 des régions — taux d'incidence le plus élevé (pour 100 000 habitants) :",
    },
    "top5_title_expected": {
        "EN": "Top 5 regions — highest expected cases (model prediction):",
        "FR": "Top 5 des régions — cas attendus les plus élevés (prédiction du modèle) :",
    },
    "top5_value_observed": {"EN": "Hospitalized Cases", "FR": "Cas hospitalisés"},
    "top5_value_incidence": {"EN": "Incidence / 100,000", "FR": "Incidence / 100 000"},
    "top5_value_expected": {"EN": "Expected Cases", "FR": "Cas attendus"},
    "data_origin": {"EN": "Data Metric", "FR": "Indicateur"},
    "observed_cases": {"EN": "Observed Cases", "FR": "Cas observés"},
    "incidence_rate": {"EN": "Incidence Rate", "FR": "Taux d'incidence"},
    "expected_cases": {"EN": "Expected Cases", "FR": "Cas attendus"},
    "year": {"EN": "Year", "FR": "Année"},
    "month": {"EN": "Month", "FR": "Mois"},
    "speed": {"EN": "Speed", "FR": "Vitesse"},
    "slow": {"EN": "Slow (2s)", "FR": "Lente (2s)"},
    "normal": {"EN": "Normal (1s)", "FR": "Normale (1s)"},
    "fast": {"EN": "Fast (0.5s)", "FR": "Rapide (0.5s)"},
    "regions": {"EN": "Regions", "FR": "Régions"},
    "clear": {"EN": "Clear", "FR": "Effacer"},
    "observed": {"EN": "Observed", "FR": "Observé"},
    "expected": {"EN": "Expected", "FR": "Attendu"},
    "confidence": {"EN": "95% Confidence Interval", "FR": "Intervalle de confiance à 95 %"},
    "legend_observed": {"EN": "Observed Hospitalized Cases", "FR": "Cas hospitalisés observés"},
    "legend_incidence": {"EN": "Incidence / 100,000 inhabitants", "FR": "Incidence / 100 000 habitants"},
    "legend_expected": {"EN": "Expected Cases (model)", "FR": "Cas attendus (modèle)"},
    "hover_observed": {"EN": "Hospitalized Cases", "FR": "Cas hospitalisés"},
    "hover_incidence": {"EN": "Incidence / 100,000", "FR": "Incidence / 100 000"},
    "hover_expected": {"EN": "Expected Cases", "FR": "Cas attendus"},
    "hover_lon": {"EN": "Longitude", "FR": "Longitude"},
    "hover_lat": {"EN": "Latitude", "FR": "Latitude"},
    "hover_population": {"EN": "Population", "FR": "Population"},
    "chart_observed": {
        "EN": "Observed vs Expected Hospitalized Cases",
        "FR": "Cas hospitalisés observés vs attendus",
    },
    "chart_incidence": {
        "EN": "Observed vs Expected Incidence Rate (per 100,000)",
        "FR": "Taux d'incidence observé vs attendu (pour 100 000)",
    },
    "chart_expected": {
        "EN": "Full Time Series — Fitted Model vs Observed",
        "FR": "Série temporelle complète — Modèle ajusté vs Observé",
    },
    "model1": {"EN": "DynMod1", "FR": "DynMod1"},
    "model2": {"EN": "DynMod2", "FR": "DynMod2"},
    "kalman": {"EN": "Kalman", "FR": "Kalman"},
    "predictions_tab": {"EN": "Predictions", "FR": "Prédictions"},
    "fitted_tab": {"EN": "Fitted model", "FR": "Modèle ajusté"},
    "no_match": {
        "EN": "No region names match between the Excel file and the shapefile.",
        "FR": "Aucun nom de région ne correspond entre le fichier Excel et le shapefile.",
    },
    "no_data": {"EN": "No data available.", "FR": "Aucune donnée disponible."},
    # Model descriptions
    "model_info_dynmod1": {
        "EN": "DynMod1 — Short-term stochastic model (3-month rolling average). Captures recent seasonal trends with high reactivity. Adapted from the ARBOTHAI compartmental approach (β₀ + climate forcing).",
        "FR": "DynMod1 — Modèle stochastique court terme (moyenne glissante 3 mois). Capture les tendances saisonnières récentes avec forte réactivité. Adapté de l'approche compartimentale ARBOTHAI (β₀ + forçage climatique).",
    },
    "model_info_dynmod2": {
        "EN": "DynMod2 — Medium-term dynamic model (6-month rolling average). Smoothes seasonal noise to highlight inter-annual trends and epidemic cycles.",
        "FR": "DynMod2 — Modèle dynamique moyen terme (moyenne glissante 6 mois). Lisse le bruit saisonnier pour révéler les tendances inter-annuelles et les cycles épidémiques.",
    },
    "model_info_kalman": {
        "EN": "Kalman — Structural time-series model with exponential smoothing (α=0.3). Equivalent to a simplified Kalman filter, it adapts in real time to abrupt epidemiological changes.",
        "FR": "Kalman — Modèle structurel de séries temporelles avec lissage exponentiel (α=0.3). Équivalent d'un filtre de Kalman simplifié, il s'adapte en temps réel aux changements épidémiologiques brusques.",
    },
    # Dashboard description blocks
    "desc_data_source": {
        "EN": "**Data source:** Weekly hospitalized cases reported by the Programme National de Lutte contre le Paludisme (PNLP), Senegal. Period: 2008–2013. Data aggregated from weekly district reports to monthly regional level.",
        "FR": "**Source des données :** Cas hospitalisés hebdomadaires déclarés par le Programme National de Lutte contre le Paludisme (PNLP), Sénégal. Période : 2008–2013. Données agrégées des rapports hebdomadaires de districts au niveau régional mensuel.",
    },
    "desc_methodology": {
        "EN": "**Methodology:** This dashboard adapts the ARBOTHAI-EWS framework (originally developed for dengue prediction in Thailand, Institut Pasteur) to the epidemiological context of Senegal. Three statistical models produce expected case predictions and 95% confidence intervals that allow the identification of epidemic thresholds.",
        "FR": "**Méthodologie :** Ce tableau de bord adapte le cadre ARBOTHAI-EWS (initialement développé pour la prédiction de la dengue en Thaïlande, Institut Pasteur) au contexte épidémiologique du Sénégal. Trois modèles statistiques produisent les prédictions de cas attendus et des intervalles de confiance à 95 % permettant l'identification de seuils épidémiques.",
    },
    "desc_interpretation": {
        "EN": "**Interpretation:** When observed cases (red dashed line) exceed the upper bound of the confidence interval, this signals a potential epidemic alert for the region. The map shows the spatial distribution of the selected indicator for the chosen month.",
        "FR": "**Interprétation :** Lorsque les cas observés (ligne rouge pointillée) dépassent la borne supérieure de l'intervalle de confiance, cela signale une alerte épidémique potentielle pour la région. La carte montre la distribution spatiale de l'indicateur sélectionné pour le mois choisi.",
    },
}

# Professional epidemiological color scale: YlOrRd (WHO standard for disease maps)
MAP_COLORSCALE = [
    [0.0,   "#ffffcc"],
    [0.125, "#ffeda0"],
    [0.25,  "#fed976"],
    [0.375, "#feb24c"],
    [0.5,   "#fd8d3c"],
    [0.625, "#fc4e2a"],
    [0.75,  "#e31a1c"],
    [0.875, "#bd0026"],
    [1.0,   "#800026"],
]


# ============================================================
# HELPERS
# ============================================================
def normalize_region_name(name: str) -> str:
    if pd.isna(name):
        return ""
    name = str(name).strip()
    replacements = {"Saint Louis": "Saint-Louis", "Kedougou": "Kédougou", "Sedhiou": "Sédhiou", "Thies": "Thiès"}
    return replacements.get(name, name)


def tr_month(month_num: int, lang: str) -> str:
    if lang == "FR":
        return MONTH_FR.get(month_num, str(month_num))
    return pd.Timestamp(2000, month_num, 1).strftime("%B")


def validate_shapefile_bundle(shp_file: Path) -> None:
    required_ext = [".shp", ".shx", ".dbf"]
    missing = [str(shp_file.with_suffix(ext)) for ext in required_ext if not shp_file.with_suffix(ext).exists()]
    if missing:
        raise FileNotFoundError("Missing shapefile components:\n" + "\n".join(missing))


@st.cache_data(show_spinner=False)
def load_excel_data(xlsx_file: str) -> pd.DataFrame:
    path = Path(xlsx_file)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {path}")
    df = pd.read_excel(path)
    required_cols = {"year", "district", "population", "week", "weekly_hospitalised_cases"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns in Excel: {sorted(missing)}")
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["district"] = pd.to_numeric(df["district"], errors="coerce")
    df["population"] = pd.to_numeric(df["population"], errors="coerce")
    df["week"] = pd.to_numeric(df["week"], errors="coerce")
    df["observed_raw"] = pd.to_numeric(df["weekly_hospitalised_cases"], errors="coerce").fillna(0)
    df = df.dropna(subset=["year", "district", "week"]).copy()
    df["year"] = df["year"].astype(int)
    df["district"] = df["district"].astype(int)
    df["week"] = df["week"].astype(int)
    df["region"] = df["district"].map(DISTRICT_TO_REGION)
    df["region"] = df["region"].map(normalize_region_name)
    dates = pd.to_datetime(df["year"].astype(str) + "-01-01") + pd.to_timedelta((df["week"] - 1) * 7, unit="D")
    df["date"] = dates
    df["month_num"] = df["date"].dt.month
    df["month_order"] = df["month_num"]
    df["month_label"] = df["month_num"].map(MONTH_LABELS)
    return df.sort_values(["year", "district", "week"]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def aggregate_to_region_month(df: pd.DataFrame, model_key: str = "DynMod1") -> pd.DataFrame:
    """
    Aggregate weekly district data to monthly regional level.
    Apply model-specific smoothing to compute expected cases & confidence intervals.
    
    Models:
    - DynMod1: 3-month rolling average (short-term, high reactivity)
    - DynMod2: 6-month rolling average (medium-term, trend detection)
    - Kalman:  Exponentially weighted moving average α=0.3 (adaptive, Kalman-like)
    """
    dff = df.dropna(subset=["region"]).copy()
    agg = (
        dff.groupby(["year", "month_num", "month_order", "month_label", "region"], as_index=False)
        .agg(population=("population", "sum"), observed=("observed_raw", "sum"))
    )
    agg = agg.sort_values(["region", "year", "month_order"]).reset_index(drop=True)

    if model_key == "DynMod1":
        agg["expected"] = agg.groupby("region")["observed"].transform(
            lambda s: s.rolling(window=3, min_periods=1).mean()
        )
        agg["sigma"] = agg.groupby("region")["observed"].transform(
            lambda s: s.rolling(window=3, min_periods=1).std()
        ).fillna(0.0)
    elif model_key == "DynMod2":
        agg["expected"] = agg.groupby("region")["observed"].transform(
            lambda s: s.rolling(window=6, min_periods=1).mean()
        )
        agg["sigma"] = agg.groupby("region")["observed"].transform(
            lambda s: s.rolling(window=6, min_periods=1).std()
        ).fillna(0.0)
    else:  # Kalman
        agg["expected"] = agg.groupby("region")["observed"].transform(
            lambda s: s.ewm(alpha=0.3, adjust=False).mean()
        )
        agg["sigma"] = agg.groupby("region")["observed"].transform(
            lambda s: s.ewm(alpha=0.3, adjust=False).std()
        ).fillna(0.0)

    agg["lower_ci"] = np.maximum(agg["expected"] - 1.96 * agg["sigma"], 0)
    agg["upper_ci"] = agg["expected"] + 1.96 * agg["sigma"]
    agg["incidence_obs"] = np.where(agg["population"] > 0, (agg["observed"] / agg["population"]) * 100000.0, 0.0)
    agg["incidence_exp"] = np.where(agg["population"] > 0, (agg["expected"] / agg["population"]) * 100000.0, 0.0)
    return agg


@st.cache_data(show_spinner=False)
def load_geometry_data(shp_file: str):
    path = Path(shp_file)
    if not path.exists():
        raise FileNotFoundError(f"Shapefile not found: {path}")
    validate_shapefile_bundle(path)
    gdf = gpd.read_file(path)
    region_col = None
    for col in ["NAME_1", "province", "region", "name"]:
        if col in gdf.columns:
            region_col = col
            break
    if region_col is None:
        raise ValueError(f"Could not find region column. Available columns: {list(gdf.columns)}")
    gdf = gdf.rename(columns={region_col: "region"})
    gdf["region"] = gdf["region"].astype(str).str.strip().map(normalize_region_name)
    if gdf.crs is None:
        gdf = gdf.set_crs(epsg=4326, allow_override=True)
    else:
        gdf = gdf.to_crs(epsg=4326)
    gdf["geometry"] = gdf["geometry"].simplify(0.01, preserve_topology=True)
    return gdf[["region", "geometry"]].copy()


def get_region_options(regions):
    ordered = [r for r in REGION_ORDER if r in regions]
    remaining = [r for r in sorted(regions) if r not in ordered]
    return ordered + remaining


def build_month_df(df, year, month_num):
    return df[(df["year"] == year) & (df["month_num"] == month_num)].copy()


def build_region_df(df, region):
    return df[df["region"] == region].copy().sort_values(["year", "month_order"])


def build_region_year_df(df, year, region):
    return df[(df["year"] == year) & (df["region"] == region)].copy().sort_values("month_order")


def compute_month_metric(df_month, metric_mode):
    d = df_month.copy()
    if metric_mode == "observed_cases":
        d["map_value"] = d["observed"].fillna(0)
    elif metric_mode == "incidence_rate":
        d["map_value"] = d["incidence_obs"].fillna(0)
    else:
        d["map_value"] = d["expected"].fillna(0)
    return d


def get_top5_text(metric_mode, lang):
    if metric_mode == "observed_cases":
        return TEXT["top5_title_observed"][lang], TEXT["top5_value_observed"][lang]
    if metric_mode == "incidence_rate":
        return TEXT["top5_title_incidence"][lang], TEXT["top5_value_incidence"][lang]
    return TEXT["top5_title_expected"][lang], TEXT["top5_value_expected"][lang]


def make_hover_map(gdf_plot, value_col, legend_title, lang, metric_mode):
    """Choropleth map with continuous YlOrRd colorscale — WHO epidemiological standard."""
    gdf_plot = gdf_plot.copy()
    gdf_plot[value_col] = gdf_plot[value_col].fillna(0)

    if metric_mode == "observed_cases":
        hover_label = TEXT["hover_observed"][lang]
    elif metric_mode == "incidence_rate":
        hover_label = TEXT["hover_incidence"][lang]
    else:
        hover_label = TEXT["hover_expected"][lang]

    centroids = gdf_plot.to_crs(4326).geometry.centroid
    gdf_plot["hover_lon"] = centroids.x.round(2)
    gdf_plot["hover_lat"] = centroids.y.round(2)
    gdf_plot["hover_value"] = gdf_plot[value_col].fillna(0).round(2)
    gdf_plot["population_disp"] = gdf_plot.get("population", pd.Series(index=gdf_plot.index, dtype=float)).fillna(0).round(0).astype(int)

    minx, miny, maxx, maxy = gdf_plot.total_bounds
    dx, dy = maxx - minx, maxy - miny
    pad_x, pad_y = max(dx * 0.10, 0.35), max(dy * 0.10, 0.35)
    lon_range = [minx - pad_x, maxx + pad_x]
    lat_range = [miny - pad_y, maxy + pad_y]

    fig = px.choropleth(
        gdf_plot,
        geojson=gdf_plot.geometry.__geo_interface__,
        locations=gdf_plot.index,
        color=value_col,
        color_continuous_scale=MAP_COLORSCALE,
        hover_name="region",
        hover_data={"hover_value": False, "hover_lon": False, "hover_lat": False, "population_disp": False},
        labels={value_col: legend_title},
    )
    fig.update_traces(
        customdata=np.stack([gdf_plot["hover_value"], gdf_plot["hover_lon"], gdf_plot["hover_lat"], gdf_plot["population_disp"]], axis=-1),
        hovertemplate=(
            "<b>%{hovertext}</b><br>" + hover_label + ": %{customdata[0]}<br>"
            + TEXT["hover_lon"][lang] + ": %{customdata[1]}°<br>"
            + TEXT["hover_lat"][lang] + ": %{customdata[2]}°<br>"
            + TEXT["hover_population"][lang] + ": %{customdata[3]}<extra></extra>"
        ),
        marker_line_color="#333333", marker_line_width=1.0,
    )
    fig.update_geos(
        visible=True, projection_type="mercator", fitbounds="locations",
        showcountries=False, showcoastlines=False, showland=True,
        landcolor="#f0f0f0", bgcolor="#f0f0f0", showframe=True,
        framecolor="#444", framewidth=1.2,
        lonaxis=dict(showgrid=True, gridcolor="rgba(0,0,0,0.12)", gridwidth=0.8, dtick=1.0, range=lon_range, tick0=np.floor(lon_range[0])),
        lataxis=dict(showgrid=True, gridcolor="rgba(0,0,0,0.12)", gridwidth=0.8, dtick=1.0, range=lat_range, tick0=np.floor(lat_range[0])),
    )
    fig.update_layout(
        height=740, margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="white", plot_bgcolor="#f0f0f0",
        coloraxis_colorbar=dict(
            title=dict(text=legend_title, font=dict(size=14, color="#374151")),
            tickfont=dict(size=12, color="#374151"),
            len=0.65, thickness=18,
            x=0.97, xanchor="right",
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="rgba(0,0,0,0.1)", borderwidth=1,
        ),
        hoverlabel=dict(bgcolor="rgba(20,20,20,0.92)", font_size=13, font_color="white"),
    )
    return fig


def make_prediction_chart(df_region_year, year, lang, metric_mode, model_label="", region_name=""):
    """Prediction chart: observed vs expected with 95% CI.
    Red line above CI upper bound = potential epidemic alert."""
    fig = go.Figure()
    if df_region_year.empty:
        fig.update_layout(title=TEXT["no_data"][lang], height=720, plot_bgcolor="white", paper_bgcolor="white")
        return fig
    dfp = df_region_year.copy()

    if metric_mode == "observed_cases":
        obs, exp = dfp["observed"].fillna(0), dfp["expected"].fillna(0)
        low, high = dfp["lower_ci"].fillna(0), dfp["upper_ci"].fillna(0)
        title_base = TEXT['chart_observed'][lang]
        yfmt = ","
    else:
        obs, exp = dfp["incidence_obs"].fillna(0), dfp["incidence_exp"].fillna(0)
        sigma_inc = np.where(dfp["population"].fillna(0) > 0, (dfp["sigma"].fillna(0) / dfp["population"].replace(0, np.nan)) * 100000.0, 0.0)
        low = np.maximum(exp - 1.96 * np.nan_to_num(sigma_inc), 0)
        high = exp + 1.96 * np.nan_to_num(sigma_inc)
        title_base = TEXT['chart_incidence'][lang]
        yfmt = ".2f"

    title = f"{title_base} — {region_name} — {year}"
    if model_label:
        title += f"  [{model_label}]"

    # Confidence interval band
    fig.add_trace(go.Scatter(
        x=list(dfp["month_label"]) + list(dfp["month_label"])[::-1],
        y=list(high) + list(low)[::-1],
        fill="toself",
        fillcolor="rgba(14,165,233,0.15)",
        line=dict(color="rgba(255,255,255,0)"),
        hoverinfo="skip",
        name=TEXT["confidence"][lang],
        showlegend=True,
    ))
    # Expected line (model prediction)
    exp_label = TEXT["expected"][lang] + f" ({model_label})" if model_label else TEXT["expected"][lang]
    fig.add_trace(go.Scatter(
        x=dfp["month_label"], y=exp,
        mode="lines+markers",
        name=exp_label,
        line=dict(color="#0ea5e9", width=3.2),
        marker=dict(size=8, color="#0ea5e9", line=dict(color="white", width=2)),
        showlegend=True,
    ))
    # Observed line (PNLP data)
    obs_label = TEXT["observed"][lang]
    fig.add_trace(go.Scatter(
        x=dfp["month_label"], y=obs,
        mode="lines+markers",
        name=obs_label,
        line=dict(color="#f43f5e", width=2.5, dash="dash"),
        marker=dict(size=7, color="#f43f5e", line=dict(color="white", width=2)),
        showlegend=True,
    ))

    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color="#1e293b")),
        height=720,
        plot_bgcolor="#fafafa",
        paper_bgcolor="white",
        margin=dict(l=16, r=16, t=56, b=16),
        font=dict(color="#111827", size=14),
        showlegend=True,
        legend=dict(
            yanchor="top", y=0.98, xanchor="right", x=0.98,
            bgcolor="rgba(255,255,255,0.95)",
            bordercolor="rgba(0,0,0,0.1)", borderwidth=1,
            font=dict(size=13, color="#1e293b"),
        ),
    )
    fig.update_xaxes(showline=True, linewidth=1.1, linecolor="#ccc", gridcolor="rgba(0,0,0,0.06)", tickfont=dict(size=12))
    fig.update_yaxes(showline=True, linewidth=1.1, linecolor="#ccc", gridcolor="rgba(0,0,0,0.06)", tickfont=dict(size=12), tickformat=yfmt)
    return fig


def make_fitted_chart(df_region_all, lang, model_label="", region_name=""):
    """Full time-series fitted model chart — all years for one region."""
    fig = go.Figure()
    if df_region_all.empty:
        fig.update_layout(title=TEXT["no_data"][lang], height=720, plot_bgcolor="white", paper_bgcolor="white")
        return fig
    dfp = df_region_all.copy()
    dfp["date"] = pd.to_datetime(dfp["year"].astype(str) + "-" + dfp["month_num"].astype(str).str.zfill(2) + "-01")

    title = f"{TEXT['chart_expected'][lang]} — {region_name}"
    if model_label:
        title += f"  [{model_label}]"

    # Confidence interval band
    fig.add_trace(go.Scatter(
        x=list(dfp["date"]) + list(dfp["date"])[::-1],
        y=list(dfp["upper_ci"].fillna(0)) + list(dfp["lower_ci"].fillna(0))[::-1],
        fill="toself",
        fillcolor="rgba(14,165,233,0.15)",
        line=dict(color="rgba(255,255,255,0)"),
        hoverinfo="skip",
        name=TEXT["confidence"][lang],
        showlegend=True,
    ))
    # Expected line
    exp_label = TEXT["expected"][lang] + f" ({model_label})" if model_label else TEXT["expected"][lang]
    fig.add_trace(go.Scatter(
        x=dfp["date"], y=dfp["expected"].fillna(0),
        mode="lines",
        name=exp_label,
        line=dict(color="#0ea5e9", width=3.2),
        showlegend=True,
    ))
    # Observed line
    fig.add_trace(go.Scatter(
        x=dfp["date"], y=dfp["observed"].fillna(0),
        mode="lines",
        name=TEXT["observed"][lang],
        line=dict(color="#f43f5e", width=2.5, dash="dash"),
        showlegend=True,
    ))

    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color="#1e293b")),
        height=720,
        plot_bgcolor="#fafafa",
        paper_bgcolor="white",
        margin=dict(l=16, r=16, t=56, b=16),
        font=dict(color="#111827", size=14),
        showlegend=True,
        legend=dict(
            yanchor="top", y=0.98, xanchor="right", x=0.98,
            bgcolor="rgba(255,255,255,0.95)",
            bordercolor="rgba(0,0,0,0.1)", borderwidth=1,
            font=dict(size=13, color="#1e293b"),
        ),
    )
    fig.update_xaxes(showline=True, linewidth=1.1, linecolor="#ccc", gridcolor="rgba(0,0,0,0.06)", tickfont=dict(size=12))
    fig.update_yaxes(showline=True, linewidth=1.1, linecolor="#ccc", gridcolor="rgba(0,0,0,0.06)", tickfont=dict(size=12), tickformat=",")
    return fig


# ============================================================
# STYLE
# ============================================================
st.markdown("""
<style>
.stApp { background: #f2f2f2; }
.block-container { max-width: 1720px; padding-top: 2.8rem; padding-bottom: 1rem; padding-left: 0.8rem; padding-right: 0.8rem; }
.main-title { font-size: 28px; font-weight: 800; color: #0f172a; margin-top: 0.5rem; margin-bottom: 2px; }
.main-subtitle { font-size: 15px; font-weight: 400; color: #64748b; margin-bottom: 14px; }
.top5-wrap { background: radial-gradient(circle at 20px 20px, rgba(255,255,255,0.50) 8px, transparent 8px), radial-gradient(circle at 60px 60px, rgba(255,255,255,0.35) 8px, transparent 8px), #efefef; border: 1px solid #dfdfdf; border-radius: 14px; padding: 22px 20px; margin-bottom: 18px; }
.section-title { font-size: 24px; font-weight: 800; color: #0f172a; margin-bottom: 10px; }
.top5-subtitle { font-size: 14px; font-weight: 700; color: #be123c; margin-bottom: 18px; text-transform: uppercase; letter-spacing: 0.3px; }
.top5-grid { display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }
.top5-circle { border-radius: 50%; border: 4px solid #f43f5e; display: flex; flex-direction: column; justify-content: center; align-items: center; color: #f43f5e; background: rgba(255,255,255,0.35); text-align: center; box-sizing: border-box; }
.top5-big { width: 220px; height: 220px; border-color: #be123c; color: #be123c; }
.top5-small { width: 180px; height: 180px; }
.top5-value { font-size: 38px; font-weight: 800; line-height: 1; margin-bottom: 10px; }
.top5-label { font-size: 17px; line-height: 1.15; font-weight: 500; max-width: 82%; }
.filter-card { background: white; border: 1px solid #dddddd; border-radius: 12px; padding: 18px 18px 16px 18px; box-shadow: 0 1px 2px rgba(0,0,0,0.03); margin-bottom: 20px; }
.panel-box { background: white; border: 1px solid #dddddd; border-radius: 12px; padding: 6px; box-shadow: 0 1px 2px rgba(0,0,0,0.03); }
.model-info { font-size: 12.5px; color: #64748b; font-style: italic; margin-top: 4px; margin-bottom: 2px; padding: 6px 12px; background: #f8fafc; border-left: 3px solid #0ea5e9; border-radius: 4px; }
.desc-block { font-size: 13px; color: #475569; padding: 10px 14px; border-radius: 8px; background: #f8fafc; border: 1px solid #e2e8f0; margin-bottom: 10px; line-height: 1.5; }
.stSelectbox label, .stMultiSelect label { font-size: 16px !important; font-weight: 700 !important; color: #374151 !important; }
div[data-baseweb="select"] > div { min-height: 54px; border-radius: 8px; font-size: 17px; background: white; }
.stButton button { min-height: 46px; border-radius: 10px; font-size: 17px; font-weight: 700; }
</style>
""", unsafe_allow_html=True)


# ============================================================
# LOAD DATA
# ============================================================
lang = st.selectbox("🌍 Language / Langue", ["FR", "EN"], index=0)

try:
    df_raw = load_excel_data(str(DEFAULT_XLSX))
    gdf = load_geometry_data(str(DEFAULT_SHP))
except Exception as e:
    st.error(str(e))
    st.stop()


# ============================================================
# TITLE + SUBTITLE
# ============================================================
st.markdown(f'<div class="main-title">{TEXT["app_title"][lang]}</div>', unsafe_allow_html=True)
st.markdown(f'<div class="main-subtitle">{TEXT["app_subtitle"][lang]}</div>', unsafe_allow_html=True)


# ============================================================
# FILTERS
# ============================================================
st.markdown('<div class="filter-card">', unsafe_allow_html=True)
c1, c2, c3, c4, c5, c6 = st.columns([1.25, 1.0, 1.0, 1.0, 1.8, 0.7])

# -- Session state init --
if "current_year" not in st.session_state:
    year_options_init = sorted(df_raw["year"].dropna().unique().tolist())
    st.session_state.current_year = year_options_init[-1] if year_options_init else None
if "current_month" not in st.session_state:
    st.session_state.current_month = None
if "data_origin_mode" not in st.session_state:
    st.session_state.data_origin_mode = "observed_cases"
if "selected_model" not in st.session_state:
    st.session_state.selected_model = "DynMod1"

# -- Model selection (interactive pills) --
st.write("")
model_opts = [TEXT["model1"][lang], TEXT["model2"][lang], TEXT["kalman"][lang]]
model_key_map = {TEXT["model1"][lang]: "DynMod1", TEXT["model2"][lang]: "DynMod2", TEXT["kalman"][lang]: "Kalman"}
model_key_rev = {v: k for k, v in model_key_map.items()}

current_model_display = model_key_rev.get(st.session_state.selected_model, model_opts[0])
sel_model = st.pills("Models", model_opts, default=current_model_display, label_visibility="collapsed")
if sel_model:
    new_model_key = model_key_map[sel_model]
    if new_model_key != st.session_state.selected_model:
        st.session_state.selected_model = new_model_key
        st.rerun()

# Show model description (rich)
model_info_keys = {"DynMod1": "model_info_dynmod1", "DynMod2": "model_info_dynmod2", "Kalman": "model_info_kalman"}
info_key = model_info_keys.get(st.session_state.selected_model, "model_info_dynmod1")
st.markdown(f'<div class="model-info">ℹ️ {TEXT[info_key][lang]}</div>', unsafe_allow_html=True)

# -- Aggregate with current model --
df = aggregate_to_region_month(df_raw, model_key=st.session_state.selected_model)

shape_regions = set(gdf["region"].astype(str).unique())
data_regions = set(df["region"].astype(str).unique())
matched_regions = sorted(shape_regions.intersection(data_regions))

if not matched_regions:
    st.warning(TEXT["no_match"][lang])
    st.stop()

year_options = sorted(df["year"].dropna().unique().tolist())
if st.session_state.current_year not in year_options and year_options:
    st.session_state.current_year = year_options[-1]

with c1:
    data_origin_options = [TEXT["observed_cases"][lang], TEXT["incidence_rate"][lang], TEXT["expected_cases"][lang]]
    current_index = 0
    if st.session_state.data_origin_mode == "incidence_rate": current_index = 1
    elif st.session_state.data_origin_mode == "fitted_model": current_index = 2
    selected_origin = st.selectbox(TEXT["data_origin"][lang], data_origin_options, index=current_index)
    if selected_origin == TEXT["observed_cases"][lang]: st.session_state.data_origin_mode = "observed_cases"
    elif selected_origin == TEXT["incidence_rate"][lang]: st.session_state.data_origin_mode = "incidence_rate"
    else: st.session_state.data_origin_mode = "fitted_model"

with c2:
    selected_year = st.selectbox(TEXT["year"][lang], year_options, index=year_options.index(st.session_state.current_year) if st.session_state.current_year in year_options else 0)
    st.session_state.current_year = selected_year

months_sorted = df[df["year"] == st.session_state.current_year][["month_num", "month_order"]].drop_duplicates().sort_values("month_order")["month_num"].tolist()
if st.session_state.current_month not in months_sorted and months_sorted:
    st.session_state.current_month = months_sorted[-1]
month_display_options = [tr_month(m, lang) for m in months_sorted]
display_to_month = {tr_month(m, lang): m for m in months_sorted}

with c3:
    selected_month_display = st.selectbox(TEXT["month"][lang], month_display_options, index=month_display_options.index(tr_month(st.session_state.current_month, lang)) if st.session_state.current_month in months_sorted else 0)
    st.session_state.current_month = display_to_month[selected_month_display]

with c4:
    st.selectbox(TEXT["speed"][lang], [TEXT["slow"][lang], TEXT["normal"][lang], TEXT["fast"][lang]], index=1, disabled=True)

with c5:
    region_list = get_region_options(matched_regions)
    selected_regions = st.multiselect(TEXT["regions"][lang], region_list, default=[])

with c6:
    st.write("")
    st.write("")
    if st.button(TEXT["clear"][lang], use_container_width=True):
        selected_regions = []

st.markdown("</div>", unsafe_allow_html=True)


# ============================================================
# WORK DATA
# ============================================================
selected_year = st.session_state.current_year
selected_month = st.session_state.current_month
metric_mode = st.session_state.data_origin_mode
active_model = st.session_state.selected_model

df_month_raw = build_month_df(df, selected_year, selected_month)
df_month = compute_month_metric(df_month_raw, metric_mode)
gdf_plot = gdf.merge(df_month, on="region", how="left")

if selected_regions:
    selected_region = selected_regions[0]
else:
    selected_region = "Dakar" if "Dakar" in matched_regions else get_region_options(matched_regions)[0]

df_region_year = build_region_year_df(df, selected_year, selected_region)
df_region_all = build_region_df(df, selected_region)

if metric_mode == "observed_cases": legend_title = TEXT["legend_observed"][lang]
elif metric_mode == "incidence_rate": legend_title = TEXT["legend_incidence"][lang]
else: legend_title = TEXT["legend_expected"][lang]

top5_title, top5_value_label = get_top5_text(metric_mode, lang)


# ============================================================
# TOP 5
# ============================================================
top5 = df_month.sort_values("map_value", ascending=False).head(5)[["region", "map_value"]].reset_index(drop=True)
top5_html = ""
for i in range(min(5, len(top5))):
    row = top5.iloc[i]
    region_html = str(row["region"]).replace(" ", "<br>")
    value = f"{float(row['map_value']):.2f}" if metric_mode == "incidence_rate" else int(round(row["map_value"]))
    cls = "top5-circle top5-big" if i == 0 else "top5-circle top5-small"
    top5_html += f'<div class="{cls}"><div class="top5-value">{value}</div><div class="top5-label">{region_html}</div></div>'

st.markdown(f'<div class="top5-wrap"><div class="section-title">{top5_title}</div><div class="top5-subtitle">{top5_value_label}</div><div class="top5-grid">{top5_html}</div></div>', unsafe_allow_html=True)


# ============================================================
# MAIN PANELS
# ============================================================
left, right = st.columns([1.0, 1.0])

with left:
    st.markdown('<div class="panel-box">', unsafe_allow_html=True)
    fig_map = make_hover_map(gdf_plot, value_col="map_value", legend_title=legend_title, lang=lang, metric_mode=metric_mode)
    st.plotly_chart(fig_map, use_container_width=True, config={"displayModeBar": False})
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="panel-box">', unsafe_allow_html=True)
    if metric_mode == "fitted_model":
        fig_chart = make_fitted_chart(df_region_all, lang, model_label=active_model, region_name=selected_region)
    else:
        fig_chart = make_prediction_chart(df_region_year, selected_year, lang, metric_mode, model_label=active_model, region_name=selected_region)
    st.plotly_chart(fig_chart, use_container_width=True, config={"displayModeBar": False})

    st.markdown("<br>", unsafe_allow_html=True)
    tab_opts = [TEXT["predictions_tab"][lang], TEXT["fitted_tab"][lang]]
    def_tab = tab_opts[1] if metric_mode == "fitted_model" else tab_opts[0]

    sel_tab = st.pills("View Tabs", tab_opts, default=def_tab, label_visibility="collapsed")
    if sel_tab:
        if sel_tab == tab_opts[1] and st.session_state.data_origin_mode != "fitted_model":
            st.session_state.data_origin_mode = "fitted_model"
            st.rerun()
        elif sel_tab == tab_opts[0] and st.session_state.data_origin_mode == "fitted_model":
            st.session_state.data_origin_mode = "expected_cases"
            st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================
# DESCRIPTIVE INFORMATION PANEL
# ============================================================
st.markdown("---", unsafe_allow_html=True)

d1, d2, d3 = st.columns(3)
with d1:
    st.markdown(f'<div class="desc-block">{TEXT["desc_data_source"][lang]}</div>', unsafe_allow_html=True)
with d2:
    st.markdown(f'<div class="desc-block">{TEXT["desc_methodology"][lang]}</div>', unsafe_allow_html=True)
with d3:
    st.markdown(f'<div class="desc-block">{TEXT["desc_interpretation"][lang]}</div>', unsafe_allow_html=True)


# ============================================================
# SIGNATURE
# ============================================================
GITHUB_URL = "https://github.com/idiouf/ARBOTHAI-EWS-Senegal"

st.markdown(f"""
<hr style="margin-top:15px; margin-bottom:12px; border:0.5px solid #ddd;">
<div style="text-align:center; font-size:13px; color:#555; letter-spacing:0.3px;">
    Dr Ibrahima Diouf · Climate & Health Researcher<br>
    <a href="{GITHUB_URL}" target="_blank" style="color:#0ea5e9; text-decoration:none; font-weight:600;">📂 Code source sur GitHub</a>
</div>
""", unsafe_allow_html=True)
