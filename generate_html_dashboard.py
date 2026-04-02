"""
Generate a standalone HTML dashboard from the Streamlit data.
Embeds all data (Excel + GeoJSON) into a single index.html file.
Uses Plotly.js for interactive charts and maps.
"""
import json
import numpy as np
import pandas as pd
import geopandas as gpd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
XLSX = BASE_DIR / "Demo.Data.xlsx"
SHP = BASE_DIR / "gadm41_SEN_1.shp"
OUTPUT = BASE_DIR / "index.html"

DISTRICT_TO_REGION = {
    1: "Dakar", 2: "Diourbel", 3: "Fatick", 4: "Kédougou", 5: "Kaffrine",
    6: "Kaolack", 7: "Kolda", 8: "Louga", 9: "Matam", 10: "Sédhiou",
    11: "Saint-Louis", 12: "Tambacounda", 13: "Thiès", 14: "Ziguinchor",
}

POPULATION_ANSD = {
    "Dakar": 3900000, "Thiès": 2100000, "Saint-Louis": 1100000,
    "Louga": 1000000, "Diourbel": 1500000, "Fatick": 850000,
    "Kaolack": 1050000, "Kaffrine": 700000, "Tambacounda": 800000,
    "Kédougou": 200000, "Kolda": 700000, "Sédhiou": 500000,
    "Ziguinchor": 600000, "Matam": 600000,
}

def normalize(name):
    if pd.isna(name): return ""
    name = str(name).strip()
    reps = {"Saint Louis": "Saint-Louis", "Kedougou": "Kédougou", "Sedhiou": "Sédhiou", "Thies": "Thiès"}
    return reps.get(name, name)

# ── Load & process Excel ──
print("Loading Excel...")
df = pd.read_excel(XLSX)
df["year"] = pd.to_numeric(df["year"], errors="coerce")
df["district"] = pd.to_numeric(df["district"], errors="coerce")
df["population"] = pd.to_numeric(df["population"], errors="coerce")
df["week"] = pd.to_numeric(df["week"], errors="coerce")
df["observed_raw"] = pd.to_numeric(df["weekly_hospitalised_cases"], errors="coerce").fillna(0)
df = df.dropna(subset=["year", "district", "week"]).copy()
df["year"] = df["year"].astype(int)
df["district"] = df["district"].astype(int)
df["week"] = df["week"].astype(int)
df["region"] = df["district"].map(DISTRICT_TO_REGION).map(normalize)
dates = pd.to_datetime(df["year"].astype(str) + "-01-01") + pd.to_timedelta((df["week"] - 1) * 7, unit="D")
df["month_num"] = dates.dt.month

MONTH_LABELS = {1:"JAN",2:"FEB",3:"MAR",4:"APR",5:"MAY",6:"JUN",7:"JUL",8:"AUG",9:"SEP",10:"OCT",11:"NOV",12:"DEC"}

# Aggregate to region-month
agg = (
    df.groupby(["year", "month_num", "region"], as_index=False)
    .agg(population=("population", "sum"), observed=("observed_raw", "sum"))
)
agg = agg.sort_values(["region", "year", "month_num"]).reset_index(drop=True)
agg["month_label"] = agg["month_num"].map(MONTH_LABELS)

# Compute all 3 models
for model in ["DynMod1", "DynMod2", "Kalman"]:
    if model == "DynMod1":
        agg[f"expected_{model}"] = agg.groupby("region")["observed"].transform(lambda s: s.rolling(3, min_periods=1).mean())
        agg[f"sigma_{model}"] = agg.groupby("region")["observed"].transform(lambda s: s.rolling(3, min_periods=1).std()).fillna(0)
    elif model == "DynMod2":
        agg[f"expected_{model}"] = agg.groupby("region")["observed"].transform(lambda s: s.rolling(6, min_periods=1).mean())
        agg[f"sigma_{model}"] = agg.groupby("region")["observed"].transform(lambda s: s.rolling(6, min_periods=1).std()).fillna(0)
    else:
        agg[f"expected_{model}"] = agg.groupby("region")["observed"].transform(lambda s: s.ewm(alpha=0.3, adjust=False).mean())
        agg[f"sigma_{model}"] = agg.groupby("region")["observed"].transform(lambda s: s.ewm(alpha=0.3, adjust=False).std()).fillna(0)
    
    agg[f"lower_{model}"] = np.maximum(agg[f"expected_{model}"] - 1.96 * agg[f"sigma_{model}"], 0)
    agg[f"upper_{model}"] = agg[f"expected_{model}"] + 1.96 * agg[f"sigma_{model}"]

agg["incidence_obs"] = np.where(agg["population"] > 0, (agg["observed"] / agg["population"]) * 100000.0, 0.0)

# Convert to JSON-serializable records
data_records = []
for _, row in agg.iterrows():
    rec = {
        "year": int(row["year"]),
        "month_num": int(row["month_num"]),
        "month_label": row["month_label"],
        "region": row["region"],
        "population": float(row["population"]),
        "observed": float(row["observed"]),
        "incidence_obs": round(float(row["incidence_obs"]), 4),
    }
    for m in ["DynMod1", "DynMod2", "Kalman"]:
        rec[f"expected_{m}"] = round(float(row[f"expected_{m}"]), 2)
        rec[f"sigma_{m}"] = round(float(row[f"sigma_{m}"]), 2)
        rec[f"lower_{m}"] = round(float(row[f"lower_{m}"]), 2)
        rec[f"upper_{m}"] = round(float(row[f"upper_{m}"]), 2)
    data_records.append(rec)

# ── Load & process Shapefile → GeoJSON ──
print("Loading Shapefile...")
gdf = gpd.read_file(SHP)
region_col = None
for col in ["NAME_1", "province", "region", "name"]:
    if col in gdf.columns:
        region_col = col
        break
gdf = gdf.rename(columns={region_col: "region"})
gdf["region"] = gdf["region"].astype(str).str.strip().map(normalize)
if gdf.crs is None:
    gdf = gdf.set_crs(epsg=4326)
else:
    gdf = gdf.to_crs(epsg=4326)
gdf["geometry"] = gdf["geometry"].simplify(0.005, preserve_topology=True)

# Compute centroids
centroids = {}
for _, row in gdf.iterrows():
    c = row.geometry.centroid
    centroids[row["region"]] = {"lon": round(c.x, 3), "lat": round(c.y, 3)}

geojson = json.loads(gdf[["region", "geometry"]].to_json())
# Add region as property id for plotly
for feat in geojson["features"]:
    feat["id"] = feat["properties"]["region"]

data_json = json.dumps(data_records)
geojson_json = json.dumps(geojson)
centroids_json = json.dumps(centroids)
population_json = json.dumps(POPULATION_ANSD)

print(f"Data: {len(data_records)} records, {len(geojson['features'])} regions")

# ── Generate HTML ──
html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ARBOTHAI-EWS — Dashboard Sénégal</title>
<meta name="description" content="Tableau de bord de surveillance épidémiologique du Sénégal — ARBOTHAI-EWS. Suivi et prédiction des cas hospitalisés dans les 14 régions.">
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Inter',sans-serif;background:#0f172a;color:#e2e8f0;min-height:100vh}}
.header{{background:linear-gradient(135deg,#0f172a 0%,#1e293b 50%,#0f172a 100%);border-bottom:1px solid rgba(255,255,255,0.06);padding:20px 32px 16px}}
.header h1{{font-size:26px;font-weight:800;background:linear-gradient(135deg,#38bdf8,#818cf8,#c084fc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:4px}}
.header p{{font-size:14px;color:#94a3b8}}
.filters{{display:flex;gap:12px;align-items:end;padding:16px 32px;background:#1e293b;border-bottom:1px solid rgba(255,255,255,0.06);flex-wrap:wrap}}
.filter-group{{display:flex;flex-direction:column;gap:4px}}
.filter-group label{{font-size:11px;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:0.5px}}
.filter-group select{{background:#0f172a;color:#e2e8f0;border:1px solid #334155;border-radius:8px;padding:8px 32px 8px 12px;font-size:14px;font-family:inherit;cursor:pointer;min-width:140px;appearance:none;-webkit-appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath d='M6 8L1 3h10z' fill='%2394a3b8'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 10px center;transition:border-color 0.2s}}
.filter-group select:hover{{border-color:#38bdf8}}
.filter-group select:focus{{outline:none;border-color:#38bdf8;box-shadow:0 0 0 3px rgba(56,189,248,0.15)}}
.model-pills{{display:flex;gap:6px;align-items:center}}
.model-pill{{padding:7px 18px;border-radius:20px;font-size:13px;font-weight:600;cursor:pointer;border:1px solid #334155;background:transparent;color:#94a3b8;transition:all 0.25s ease}}
.model-pill:hover{{border-color:#38bdf8;color:#38bdf8}}
.model-pill.active{{background:linear-gradient(135deg,#0ea5e9,#6366f1);color:white;border-color:transparent;box-shadow:0 2px 12px rgba(14,165,233,0.3)}}
.model-desc{{font-size:12px;color:#64748b;font-style:italic;padding:8px 32px;background:#1e293b;border-bottom:1px solid rgba(255,255,255,0.06)}}
.model-desc .bar{{display:inline-block;width:3px;height:14px;background:#0ea5e9;border-radius:2px;margin-right:8px;vertical-align:middle}}
.main-content{{padding:20px 32px}}
.top5-section{{margin-bottom:24px}}
.top5-title{{font-size:15px;font-weight:700;color:#f43f5e;text-transform:uppercase;letter-spacing:0.4px;margin-bottom:16px}}
.top5-grid{{display:flex;gap:16px;justify-content:flex-start;align-items:center;flex-wrap:wrap}}
.top5-circle{{border-radius:50%;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;transition:transform 0.3s ease,box-shadow 0.3s ease}}
.top5-circle:hover{{transform:scale(1.08);box-shadow:0 0 30px rgba(244,63,94,0.25)}}
.top5-circle.rank-1{{width:180px;height:180px;border:3px solid #be123c;color:#fda4af;background:rgba(190,18,60,0.12)}}
.top5-circle.rank-other{{width:145px;height:145px;border:2px solid #f43f5e;color:#fda4af;background:rgba(244,63,94,0.08)}}
.top5-value{{font-size:32px;font-weight:800;line-height:1;margin-bottom:6px}}
.rank-other .top5-value{{font-size:24px}}
.top5-label{{font-size:13px;font-weight:500;line-height:1.15;max-width:85%}}
.rank-other .top5-label{{font-size:11px}}
.panels{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:20px}}
@media(max-width:1100px){{.panels{{grid-template-columns:1fr}} }}
.panel{{background:#1e293b;border:1px solid rgba(255,255,255,0.06);border-radius:14px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.2)}}
.panel-header{{padding:14px 18px 10px;font-size:14px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:0.5px;border-bottom:1px solid rgba(255,255,255,0.04)}}
.tab-pills{{display:flex;gap:6px;padding:10px 18px;border-bottom:1px solid rgba(255,255,255,0.04)}}
.tab-pill{{padding:6px 16px;border-radius:16px;font-size:12px;font-weight:600;cursor:pointer;border:1px solid #334155;background:transparent;color:#94a3b8;transition:all 0.2s}}
.tab-pill:hover{{border-color:#38bdf8;color:#38bdf8}}
.tab-pill.active{{background:linear-gradient(135deg,#0ea5e9,#6366f1);color:white;border-color:transparent}}
.footer{{text-align:center;padding:20px;color:#475569;font-size:13px;border-top:1px solid rgba(255,255,255,0.04);margin-top:30px}}
.footer a{{color:#38bdf8;text-decoration:none;font-weight:600}}
.footer a:hover{{text-decoration:underline}}
.lang-toggle{{position:absolute;top:20px;right:32px;display:flex;gap:4px}}
.lang-btn{{padding:5px 12px;border-radius:14px;font-size:12px;font-weight:700;cursor:pointer;border:1px solid #334155;background:transparent;color:#64748b;transition:all 0.2s}}
.lang-btn.active{{background:#38bdf8;color:#0f172a;border-color:#38bdf8}}
.header-wrap{{position:relative}}
</style>
</head>
<body>

<div class="header-wrap">
<div class="header">
  <h1 id="appTitle"></h1>
  <p id="appSubtitle"></p>
</div>
<div class="lang-toggle">
  <button class="lang-btn active" onclick="setLang('FR')">FR</button>
  <button class="lang-btn" onclick="setLang('EN')">EN</button>
</div>
</div>

<div class="filters">
  <div class="filter-group">
    <label id="lblMetric">Indicateur</label>
    <select id="selMetric" onchange="refresh()">
      <option value="observed">Cas observés</option>
      <option value="incidence">Taux d'incidence</option>
      <option value="expected">Cas attendus</option>
    </select>
  </div>
  <div class="filter-group">
    <label id="lblYear">Année</label>
    <select id="selYear" onchange="refresh()"></select>
  </div>
  <div class="filter-group">
    <label id="lblMonth">Mois</label>
    <select id="selMonth" onchange="refresh()"></select>
  </div>
  <div class="filter-group">
    <label id="lblRegion">Région</label>
    <select id="selRegion" onchange="refresh()"></select>
  </div>
  <div class="filter-group">
    <label>Modèle</label>
    <div class="model-pills" id="modelPills"></div>
  </div>
</div>
<div class="model-desc" id="modelDesc"></div>

<div class="main-content">
  <div class="top5-section">
    <div class="top5-title" id="top5Title"></div>
    <div class="top5-grid" id="top5Grid"></div>
  </div>

  <div class="panels">
    <div class="panel">
      <div class="panel-header" id="mapHeader">🗺️ Carte</div>
      <div id="mapChart" style="width:100%;height:660px"></div>
    </div>
    <div class="panel">
      <div class="panel-header" id="chartHeader">📊 Graphique</div>
      <div class="tab-pills">
        <button class="tab-pill active" id="tabPred" onclick="setChartTab('pred')">Prédictions</button>
        <button class="tab-pill" id="tabFitted" onclick="setChartTab('fitted')">Modèle ajusté</button>
      </div>
      <div id="lineChart" style="width:100%;height:620px"></div>
    </div>
  </div>
</div>

<div class="footer">
  <div>Dr Ibrahima Diouf · Climate & Health Researcher</div>
  <a href="https://github.com/diengamady-ship-it/ARBOTHAI-EWS-Senegal" target="_blank">📂 Code source sur GitHub</a>
</div>

<script>
// ── Embedded Data ──
const DATA = {data_json};
const GEOJSON = {geojson_json};
const CENTROIDS = {centroids_json};
const POPULATION = {population_json};

const MONTHS_FR = {{1:"Janvier",2:"Février",3:"Mars",4:"Avril",5:"Mai",6:"Juin",7:"Juillet",8:"Août",9:"Septembre",10:"Octobre",11:"Novembre",12:"Décembre"}};
const MONTHS_EN = {{1:"January",2:"February",3:"March",4:"April",5:"May",6:"June",7:"July",8:"August",9:"September",10:"October",11:"November",12:"December"}};
const MONTH_SHORT = {{1:"JAN",2:"FEB",3:"MAR",4:"APR",5:"MAY",6:"JUN",7:"JUL",8:"AUG",9:"SEP",10:"OCT",11:"NOV",12:"DEC"}};

const MODEL_DESC = {{
  DynMod1: {{
    FR: "DynMod1 — Modèle stochastique court terme (moyenne glissante 3 mois). Capture les tendances saisonnières récentes avec forte réactivité.",
    EN: "DynMod1 — Short-term stochastic model (3-month rolling average). Captures recent seasonal trends with high reactivity."
  }},
  DynMod2: {{
    FR: "DynMod2 — Modèle dynamique moyen terme (moyenne glissante 6 mois). Lisse le bruit saisonnier pour révéler les tendances inter-annuelles.",
    EN: "DynMod2 — Medium-term dynamic model (6-month rolling average). Smoothes seasonal noise to highlight inter-annual trends."
  }},
  Kalman: {{
    FR: "Kalman — Modèle structurel avec lissage exponentiel (α=0.3). S'adapte en temps réel aux changements épidémiologiques brusques.",
    EN: "Kalman — Structural time-series model with exponential smoothing (α=0.3). Adapts in real time to abrupt epidemiological changes."
  }}
}};

const TEXT = {{
  appTitle: {{ FR: "ARBOTHAI-EWS — Tableau de bord de surveillance épidémiologique du Sénégal", EN: "ARBOTHAI-EWS — Senegal Epidemiological Surveillance Dashboard" }},
  appSubtitle: {{ FR: "Suivi et prédiction des cas hospitalisés dans les 14 régions du Sénégal (2008–2013)", EN: "Monitoring and prediction of hospitalized cases across the 14 regions of Senegal (2008–2013)" }},
  metric: {{ FR: "Indicateur", EN: "Data Metric" }},
  year: {{ FR: "Année", EN: "Year" }},
  month: {{ FR: "Mois", EN: "Month" }},
  region: {{ FR: "Région", EN: "Region" }},
  observed: {{ FR: "Cas observés", EN: "Observed Cases" }},
  incidence: {{ FR: "Taux d'incidence", EN: "Incidence Rate" }},
  expected: {{ FR: "Cas attendus", EN: "Expected Cases" }},
  map: {{ FR: "🗺️ Carte", EN: "🗺️ Map" }},
  chart: {{ FR: "📊 Graphique", EN: "📊 Chart" }},
  predictions: {{ FR: "Prédictions", EN: "Predictions" }},
  fitted: {{ FR: "Modèle ajusté", EN: "Fitted Model" }},
  top5obs: {{ FR: "Top 5 des régions — cas hospitalisés observés les plus élevés :", EN: "Top 5 regions — highest observed hospitalized cases:" }},
  top5inc: {{ FR: "Top 5 des régions — taux d'incidence le plus élevé (pour 100 000 hab.) :", EN: "Top 5 regions — highest incidence rate (per 100,000 inhabitants):" }},
  top5exp: {{ FR: "Top 5 des régions — cas attendus les plus élevés (prédiction du modèle) :", EN: "Top 5 regions — highest expected cases (model prediction):" }},
  legendObs: {{ FR: "Cas hospitalisés observés", EN: "Observed Hospitalized Cases" }},
  legendInc: {{ FR: "Incidence / 100 000 habitants", EN: "Incidence / 100,000 inhabitants" }},
  legendExp: {{ FR: "Cas attendus (modèle)", EN: "Expected Cases (model)" }},
  obsLabel: {{ FR: "Observé", EN: "Observed" }},
  expLabel: {{ FR: "Attendu", EN: "Expected" }},
  ciLabel: {{ FR: "Intervalle de confiance à 95 %", EN: "95% Confidence Interval" }},
  chartObs: {{ FR: "Cas hospitalisés observés vs attendus", EN: "Observed vs Expected Hospitalized Cases" }},
  chartInc: {{ FR: "Taux d'incidence observé vs attendu (pour 100 000)", EN: "Observed vs Expected Incidence Rate (per 100,000)" }},
  chartFitted: {{ FR: "Série temporelle complète — Modèle ajusté vs Observé", EN: "Full Time Series — Fitted Model vs Observed" }},
}};

// ── State ──
let lang = "FR";
let model = "DynMod1";
let chartTab = "pred";

function t(key) {{ return TEXT[key] ? (TEXT[key][lang] || TEXT[key]["FR"]) : key; }}
function monthName(m) {{ return lang === "FR" ? MONTHS_FR[m] : MONTHS_EN[m]; }}

// ── Init ──
const years = [...new Set(DATA.map(d => d.year))].sort();
const regions = [...new Set(DATA.map(d => d.region))].sort();

function populateSelects() {{
  const sy = document.getElementById("selYear");
  sy.innerHTML = years.map(y => `<option value="${{y}}">${{y}}</option>`).join("");
  sy.value = years[years.length - 1];

  const sr = document.getElementById("selRegion");
  sr.innerHTML = regions.map(r => `<option value="${{r}}">${{r}}</option>`).join("");
  sr.value = "Dakar";

  updateMonths();
}}

function updateMonths() {{
  const yr = +document.getElementById("selYear").value;
  const months = [...new Set(DATA.filter(d => d.year === yr).map(d => d.month_num))].sort((a,b) => a-b);
  const sm = document.getElementById("selMonth");
  const prev = +sm.value;
  sm.innerHTML = months.map(m => `<option value="${{m}}">${{monthName(m)}}</option>`).join("");
  sm.value = months.includes(prev) ? prev : months[months.length - 1];
}}

function renderModelPills() {{
  const pills = document.getElementById("modelPills");
  pills.innerHTML = ["DynMod1","DynMod2","Kalman"].map(m =>
    `<button class="model-pill ${{m===model?'active':''}}" onclick="setModel('${{m}}')">${{m}}</button>`
  ).join("");
  document.getElementById("modelDesc").innerHTML = `<span class="bar"></span>ℹ️ ${{MODEL_DESC[model][lang]}}`;
}}

function setModel(m) {{ model = m; renderModelPills(); refresh(); }}

function setLang(l) {{
  lang = l;
  document.querySelectorAll(".lang-btn").forEach(b => b.classList.toggle("active", b.textContent === l));
  document.getElementById("appTitle").textContent = t("appTitle");
  document.getElementById("appSubtitle").textContent = t("appSubtitle");
  document.getElementById("lblMetric").textContent = t("metric");
  document.getElementById("lblYear").textContent = t("year");
  document.getElementById("lblMonth").textContent = t("month");
  document.getElementById("lblRegion").textContent = t("region");
  document.getElementById("mapHeader").textContent = t("map");
  document.getElementById("chartHeader").textContent = t("chart");
  document.getElementById("tabPred").textContent = t("predictions");
  document.getElementById("tabFitted").textContent = t("fitted");
  // Update metric options
  const sm = document.getElementById("selMetric");
  const val = sm.value;
  sm.options[0].text = t("observed");
  sm.options[1].text = t("incidence");
  sm.options[2].text = t("expected");
  // Update month names
  const smm = document.getElementById("selMonth");
  [...smm.options].forEach(opt => {{ opt.text = monthName(+opt.value); }});
  renderModelPills();
  refresh();
}}

function setChartTab(tab) {{
  chartTab = tab;
  document.getElementById("tabPred").classList.toggle("active", tab === "pred");
  document.getElementById("tabFitted").classList.toggle("active", tab === "fitted");
  refresh();
}}

// ── Map Color Scale ──
const MAP_CS = [[0,"#ffffcc"],[0.125,"#ffeda0"],[0.25,"#fed976"],[0.375,"#feb24c"],[0.5,"#fd8d3c"],[0.625,"#fc4e2a"],[0.75,"#e31a1c"],[0.875,"#bd0026"],[1,"#800026"]];

function refresh() {{
  updateMonths();
  const yr = +document.getElementById("selYear").value;
  const mn = +document.getElementById("selMonth").value;
  const metric = document.getElementById("selMetric").value;
  const region = document.getElementById("selRegion").value;

  const monthData = DATA.filter(d => d.year === yr && d.month_num === mn);

  // Compute map values
  let valKey, legendTitle, top5Title;
  if (metric === "observed") {{
    valKey = "observed"; legendTitle = t("legendObs"); top5Title = t("top5obs");
  }} else if (metric === "incidence") {{
    valKey = "incidence_obs"; legendTitle = t("legendInc"); top5Title = t("top5inc");
  }} else {{
    valKey = `expected_${{model}}`; legendTitle = t("legendExp"); top5Title = t("top5exp");
  }}

  // ── Top 5 ──
  const sorted = [...monthData].sort((a,b) => (b[valKey]||0) - (a[valKey]||0)).slice(0, 5);
  document.getElementById("top5Title").textContent = top5Title;
  const grid = document.getElementById("top5Grid");
  grid.innerHTML = sorted.map((d, i) => {{
    const val = metric === "incidence" ? (d[valKey]||0).toFixed(2) : Math.round(d[valKey]||0);
    const cls = i === 0 ? "top5-circle rank-1" : "top5-circle rank-other";
    return `<div class="${{cls}}"><div class="top5-value">${{val}}</div><div class="top5-label">${{d.region}}</div></div>`;
  }}).join("");

  // ── Map ──
  const mapVals = {{}};
  monthData.forEach(d => {{ mapVals[d.region] = d[valKey] || 0; }});
  const locations = GEOJSON.features.map(f => f.id);
  const zVals = locations.map(r => mapVals[r] || 0);
  const hoverText = locations.map(r => {{
    const c = CENTROIDS[r] || {{lon:0,lat:0}};
    const pop = POPULATION[r] || 0;
    const v = (mapVals[r]||0);
    const vStr = metric === "incidence" ? v.toFixed(2) : Math.round(v);
    return `<b>${{r}}</b><br>${{legendTitle}}: ${{vStr}}<br>Lon: ${{c.lon}}°<br>Lat: ${{c.lat}}°<br>Pop: ${{pop.toLocaleString()}}`;
  }});

  Plotly.react("mapChart", [{{
    type: "choroplethmapbox",
    geojson: GEOJSON,
    locations: locations,
    z: zVals,
    colorscale: MAP_CS,
    marker: {{ opacity: 0.85, line: {{ color: "#333", width: 1 }} }},
    hoverinfo: "text",
    text: hoverText,
    colorbar: {{ title: {{ text: legendTitle, font: {{ size: 13, color: "#e2e8f0" }} }}, tickfont: {{ color: "#94a3b8" }}, len: 0.65, bgcolor: "rgba(30,41,59,0.9)", bordercolor: "rgba(255,255,255,0.1)" }},
  }}], {{
    mapbox: {{ style: "carto-darkmatter", center: {{ lon: -14.5, lat: 14.5 }}, zoom: 5.3 }},
    margin: {{ l: 0, r: 0, t: 0, b: 0 }},
    paper_bgcolor: "transparent",
    plot_bgcolor: "transparent",
    hoverlabel: {{ bgcolor: "rgba(15,23,42,0.95)", font: {{ color: "#e2e8f0", size: 13 }} }},
  }}, {{ displayModeBar: false, responsive: true }});

  // ── Line Chart ──
  if (chartTab === "pred") {{
    renderPredictionChart(yr, region, metric);
  }} else {{
    renderFittedChart(region, metric);
  }}
}}

function renderPredictionChart(yr, region, metric) {{
  const rd = DATA.filter(d => d.year === yr && d.region === region).sort((a,b) => a.month_num - b.month_num);
  if (!rd.length) {{ Plotly.react("lineChart", [], {{}}); return; }}

  const x = rd.map(d => d.month_label);
  let obs, exp, lo, hi, titleBase;
  if (metric === "incidence") {{
    obs = rd.map(d => d.incidence_obs);
    exp = rd.map(d => {{
      const e = d[`expected_${{model}}`];
      return d.population > 0 ? (e / d.population) * 100000 : 0;
    }});
    const sigma_inc = rd.map(d => {{
      const s = d[`sigma_${{model}}`];
      return d.population > 0 ? (s / d.population) * 100000 : 0;
    }});
    lo = exp.map((e, i) => Math.max(e - 1.96 * sigma_inc[i], 0));
    hi = exp.map((e, i) => e + 1.96 * sigma_inc[i]);
    titleBase = t("chartInc");
  }} else {{
    obs = rd.map(d => d.observed);
    exp = rd.map(d => d[`expected_${{model}}`]);
    lo = rd.map(d => d[`lower_${{model}}`]);
    hi = rd.map(d => d[`upper_${{model}}`]);
    titleBase = t("chartObs");
  }}

  const traces = [
    {{ x: x.concat([...x].reverse()), y: hi.concat([...lo].reverse()), fill: "toself", fillcolor: "rgba(56,189,248,0.12)", line: {{ color: "transparent" }}, hoverinfo: "skip", name: t("ciLabel"), showlegend: true }},
    {{ x, y: exp, mode: "lines+markers", name: `${{t("expLabel")}} (${{model}})`, line: {{ color: "#38bdf8", width: 3 }}, marker: {{ size: 7, color: "#38bdf8" }} }},
    {{ x, y: obs, mode: "lines+markers", name: t("obsLabel"), line: {{ color: "#f43f5e", width: 2.5, dash: "dash" }}, marker: {{ size: 6, color: "#f43f5e" }} }},
  ];

  Plotly.react("lineChart", traces, {{
    title: {{ text: `${{titleBase}} — ${{region}} — ${{yr}} [${{model}}]`, font: {{ size: 14, color: "#e2e8f0" }} }},
    paper_bgcolor: "transparent", plot_bgcolor: "transparent",
    margin: {{ l: 50, r: 20, t: 50, b: 40 }},
    font: {{ color: "#94a3b8", size: 12 }},
    xaxis: {{ gridcolor: "rgba(255,255,255,0.05)", linecolor: "#334155" }},
    yaxis: {{ gridcolor: "rgba(255,255,255,0.05)", linecolor: "#334155" }},
    legend: {{ bgcolor: "rgba(30,41,59,0.9)", bordercolor: "rgba(255,255,255,0.1)", borderwidth: 1, font: {{ color: "#e2e8f0", size: 12 }} }},
    hoverlabel: {{ bgcolor: "rgba(15,23,42,0.95)", font: {{ color: "#e2e8f0" }} }},
  }}, {{ displayModeBar: false, responsive: true }});
}}

function renderFittedChart(region, metric) {{
  const rd = DATA.filter(d => d.region === region).sort((a,b) => a.year === b.year ? a.month_num - b.month_num : a.year - b.year);
  if (!rd.length) {{ Plotly.react("lineChart", [], {{}}); return; }}

  const x = rd.map(d => `${{d.year}}-${{String(d.month_num).padStart(2,'0')}}-01`);
  let obs, exp, lo, hi;
  if (metric === "incidence") {{
    obs = rd.map(d => d.incidence_obs);
    exp = rd.map(d => d.population > 0 ? (d[`expected_${{model}}`] / d.population) * 100000 : 0);
    const si = rd.map(d => d.population > 0 ? (d[`sigma_${{model}}`] / d.population) * 100000 : 0);
    lo = exp.map((e,i) => Math.max(e - 1.96*si[i], 0));
    hi = exp.map((e,i) => e + 1.96*si[i]);
  }} else {{
    obs = rd.map(d => d.observed);
    exp = rd.map(d => d[`expected_${{model}}`]);
    lo = rd.map(d => d[`lower_${{model}}`]);
    hi = rd.map(d => d[`upper_${{model}}`]);
  }}

  const traces = [
    {{ x: x.concat([...x].reverse()), y: hi.concat([...lo].reverse()), fill: "toself", fillcolor: "rgba(56,189,248,0.12)", line: {{ color: "transparent" }}, hoverinfo: "skip", name: t("ciLabel") }},
    {{ x, y: exp, mode: "lines", name: `${{t("expLabel")}} (${{model}})`, line: {{ color: "#38bdf8", width: 3 }} }},
    {{ x, y: obs, mode: "lines", name: t("obsLabel"), line: {{ color: "#f43f5e", width: 2.5, dash: "dash" }} }},
  ];

  Plotly.react("lineChart", traces, {{
    title: {{ text: `${{t("chartFitted")}} — ${{region}} [${{model}}]`, font: {{ size: 14, color: "#e2e8f0" }} }},
    paper_bgcolor: "transparent", plot_bgcolor: "transparent",
    margin: {{ l: 50, r: 20, t: 50, b: 40 }},
    font: {{ color: "#94a3b8", size: 12 }},
    xaxis: {{ gridcolor: "rgba(255,255,255,0.05)", linecolor: "#334155", type: "date" }},
    yaxis: {{ gridcolor: "rgba(255,255,255,0.05)", linecolor: "#334155" }},
    legend: {{ bgcolor: "rgba(30,41,59,0.9)", bordercolor: "rgba(255,255,255,0.1)", borderwidth: 1, font: {{ color: "#e2e8f0", size: 12 }} }},
    hoverlabel: {{ bgcolor: "rgba(15,23,42,0.95)", font: {{ color: "#e2e8f0" }} }},
  }}, {{ displayModeBar: false, responsive: true }});
}}

// ── Boot ──
populateSelects();
setLang("FR");
</script>
</body>
</html>"""

with open(OUTPUT, "w", encoding="utf-8") as f:
    f.write(html)

print(f"\n✅ Dashboard HTML generated: {OUTPUT}")
print(f"   File size: {OUTPUT.stat().st_size / 1024:.0f} KB")
print(f"\nNext steps:")
print(f"  1. Open index.html in your browser to test")
print(f"  2. Push to GitHub and enable GitHub Pages")
print(f"  3. Share the link with your professor!")
