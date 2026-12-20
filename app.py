import os
import folium
import pandas as pd
import streamlit as st
from shapely import wkt
from streamlit_folium import st_folium

# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="Weather to Road | NYC Command Center",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# Custom Styling (Background, Cards, Typography)
# ---------------------------------------------------------
st.markdown(
    """
    <style>
        .stApp {
            background: radial-gradient(circle at 15% 15%, #162238 0%, #0b1120 55%, #060913 100%);
            color: #e2e8f0;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f172a 0%, #090e1a 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.16);
        }
        .hero-banner {
            background: linear-gradient(120deg, rgba(30, 58, 138, 0.45), rgba(15, 23, 42, 0.85));
            border: 1px solid rgba(125, 211, 252, 0.22);
            border-radius: 18px;
            padding: 22px 26px;
            margin-bottom: 18px;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.35);
        }
        .hero-title {
            font-size: 1.9rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #f8fafc;
            margin: 0 0 6px 0;
        }
        .hero-sub {
            color: #cbd5e1;
            font-size: 0.98rem;
            margin: 0;
        }
        .badge-pill {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-bottom: 10px;
            background: rgba(56, 189, 248, 0.16);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.35);
        }
        .kpi-card {
            background: rgba(15, 23, 42, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 16px;
            padding: 16px 18px;
            backdrop-filter: blur(8px);
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
        }
        .kpi-label {
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #94a3b8;
            margin-bottom: 6px;
        }
        .kpi-value {
            font-size: 1.85rem;
            font-weight: 700;
            color: #f8fafc;
            line-height: 1.1;
        }
        .kpi-sub {
            font-size: 0.8rem;
            color: #64748b;
            margin-top: 6px;
        }
        .section-card {
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 16px;
            padding: 16px 18px;
            margin-top: 12px;
        }
        .legend-row {
            display: flex;
            gap: 18px;
            align-items: center;
            flex-wrap: wrap;
            margin-bottom: 10px;
            font-size: 0.88rem;
            color: #cbd5e1;
        }
        .dot {
            display: inline-block;
            width: 11px;
            height: 11px;
            border-radius: 50%;
            margin-right: 6px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# Data Loader (CSV with automatic Mock fallback)
# ---------------------------------------------------------
@st.cache_data
def load_predictions():
    csv_candidates = [
        "final_nyc_road_closures_predictions.csv",
        "data/final_nyc_road_closures_predictions.csv",
    ]
    for path in csv_candidates:
        if os.path.exists(path):
            df = pd.read_csv(path)
            return df, False, path

    mock_df = pd.DataFrame(
        {
            "street_name": [
                "FDR Drive (E 23rd St)",
                "West Side Hwy (Chelsea)",
                "Belt Pkwy (Sheepshead Bay)",
                "Brooklyn-Queens Expy",
                "Grand Central Pkwy (Exit 9)",
                "Queens Blvd (Forest Hills)",
                "Major Deegan Expy (I-87)",
                "Hylan Blvd & Midland Ave",
            ],
            "borough": [
                "Manhattan",
                "Manhattan",
                "Brooklyn",
                "Brooklyn",
                "Queens",
                "Queens",
                "Bronx",
                "Staten Island",
            ],
            "status": [
                "CLOSED",
                "CAUTION",
                "CLOSED",
                "CAUTION",
                "CAUTION",
                "CAUTION",
                "CLOSED",
                "CLOSED",
            ],
            "reason": [
                "Flood",
                "Flood",
                "Flood",
                "Snow/Ice",
                "Snow/Ice",
                "Flood",
                "Snow/Ice",
                "Flood",
            ],
            "forecast_hours": [6, 18, 12, 24, 30, 36, 12, 48],
            "the_geom": [
                "POINT (-73.9742 40.7359)",
                "POINT (-74.0060 40.7484)",
                "POINT (-73.9496 40.5855)",
                "POINT (-73.9969 40.6955)",
                "POINT (-73.8448 40.7505)",
                "POINT (-73.8448 40.7181)",
                "POINT (-73.9249 40.8225)",
                "POINT (-74.0955 40.5681)",
            ],
        }
    )
    return mock_df, True, "Mock Preview Dataset"


def find_col(df: pd.DataFrame, candidates: list[str]):
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    for col in df.columns:
        if any(cand.lower() in col.lower() for cand in candidates):
            return col
    return None


df, is_mock, source_name = load_predictions()

street_col = find_col(df, ["street_name", "street", "road", "name"])
borough_col = find_col(df, ["borough", "area", "zone"])
status_col = find_col(df, ["status", "state", "condition"])
reason_col = find_col(df, ["reason", "hazard", "cause", "weather"])
hours_col = find_col(df, ["forecast_hours", "hours", "horizon", "time"])
geom_col = find_col(df, ["the_geom", "geometry", "geom", "wkt"])

# ---------------------------------------------------------
# Hero Header
# ---------------------------------------------------------
st.markdown(
    """
    <div class="hero-banner">
        <div class="badge-pill">LIVE ADVERSE WEATHER INTELLIGENCE • NYC</div>
        <div class="hero-title">Weather to Road — NYC Road Closure Command Center</div>
        <p class="hero-sub">
            Interactive monitoring dashboard for flood and winter-weather road risks,
            closure forecasts, and borough-level impact across New York City.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

if is_mock:
    st.caption("Preview mode: displaying mock NYC coordinates until `final_nyc_road_closures_predictions.csv` is added to the repository.")
else:
    st.caption(f"Connected dataset: `{source_name}` ({len(df)} records)")

# ---------------------------------------------------------
# Sidebar Filters
# ---------------------------------------------------------
st.sidebar.markdown("## Filter Controls")
st.sidebar.markdown("Refine predicted road disruptions by area, severity, and time window.")

all_boroughs = sorted(df[borough_col].dropna().astype(str).unique().tolist()) if borough_col else []
all_statuses = sorted(df[status_col].dropna().astype(str).str.upper().unique().tolist()) if status_col else []

if st.sidebar.button("Reset Filters", use_container_width=True):
    st.rerun()

selected_boroughs = st.sidebar.multiselect(
    "Borough",
    options=all_boroughs,
    default=all_boroughs,
)

selected_statuses = st.sidebar.multiselect(
    "Road Status",
    options=all_statuses,
    default=all_statuses,
)

map_style = st.sidebar.selectbox(
    "Map Basemap",
    options=["CartoDB dark_matter", "CartoDB positron", "OpenStreetMap"],
    index=0,
)

if hours_col and pd.api.types.is_numeric_dtype(df[hours_col]):
    min_h = int(df[hours_col].min())
    max_h = max(int(df[hours_col].max()), 6)
    horizon = st.sidebar.slider("Forecast Horizon (Hours)", min_value=min_h, max_value=max_h, value=max_h, step=6)
else:
    horizon = st.sidebar.slider("Forecast Horizon (Hours)", min_value=6, max_value=48, value=48, step=6)

filtered = df.copy()
if borough_col and selected_boroughs:
    filtered = filtered[filtered[borough_col].astype(str).isin(selected_boroughs)]
if status_col and selected_statuses:
    filtered = filtered[filtered[status_col].astype(str).str.upper().isin(selected_statuses)]
if hours_col and pd.api.types.is_numeric_dtype(filtered[hours_col]):
    filtered = filtered[filtered[hours_col] <= horizon]

# ---------------------------------------------------------
# KPI Cards
# ---------------------------------------------------------
closed_count = int((filtered[status_col].astype(str).str.upper() == "CLOSED").sum()) if status_col else 0
caution_count = int((filtered[status_col].astype(str).str.upper() == "CAUTION").sum()) if status_col else 0
top_hazard = (
    str(filtered[reason_col].mode()[0])
    if (reason_col and not filtered.empty and not filtered[reason_col].mode().empty)
    else "N/A"
)
total_monitored = len(filtered)

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">Closed Roads</div>
            <div class="kpi-value" style="color:#f87171;">{closed_count}</div>
            <div class="kpi-sub">Immediate closure alerts</div>
        </div>""",
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">Caution Zones</div>
            <div class="kpi-value" style="color:#fbbf24;">{caution_count}</div>
            <div class="kpi-sub">Advisory & slowdowns</div>
        </div>""",
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">Primary Hazard</div>
            <div class="kpi-value" style="color:#38bdf8;">{top_hazard}</div>
            <div class="kpi-sub">Most frequent risk factor</div>
        </div>""",
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">Monitored Segments</div>
            <div class="kpi-value">{total_monitored}</div>
            <div class="kpi-sub">Within {horizon}h window</div>
        </div>""",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------
# Map + Borough Breakdown
# ---------------------------------------------------------
map_col, chart_col = st.columns([2.3, 1])

with map_col:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown("### Interactive NYC Risk Map")
    st.markdown(
        """
        <div class="legend-row">
            <span><span class="dot" style="background:#ef4444;"></span>CLOSED (High Risk)</span>
            <span><span class="dot" style="background:#f59e0b;"></span>CAUTION (Advisory)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nyc_map = folium.Map(location=[40.7128, -74.0060], zoom_start=11, tiles=map_style)

    if geom_col and not filtered.empty:
        for _, row in filtered.iterrows():
            status_val = str(row[status_col]).upper() if status_col else "CAUTION"
            color = "#ef4444" if status_val == "CLOSED" else "#f59e0b"
            street_val = row[street_col] if street_col else "Unnamed Street"
            reason_val = row[reason_col] if reason_col else "Weather Hazard"
            borough_val = row[borough_col] if borough_col else "NYC"

            popup_html = f"""
            <div style="font-family: Inter, Arial, sans-serif; min-width: 190px; line-height: 1.45;">
                <div style="font-weight: 700; font-size: 13px; margin-bottom: 4px;">{street_val}</div>
                <div><b>Borough:</b> {borough_val}</div>
                <div><b>Status:</b> <span style="color:{color}; font-weight:700;">{status_val}</span></div>
                <div><b>Hazard:</b> {reason_val}</div>
            </div>
            """

            try:
                geom = wkt.loads(str(row[geom_col]))
                if geom.geom_type == "Point":
                    folium.CircleMarker(
                        location=[geom.y, geom.x],
                        radius=8,
                        color="#ffffff",
                        weight=1.5,
                        fill=True,
                        fill_color=color,
                        fill_opacity=0.92,
                        popup=folium.Popup(popup_html, max_width=260),
                        tooltip=f"{street_val} ({status_val})",
                    ).add_to(nyc_map)
                elif geom.geom_type == "LineString":
                    folium.PolyLine(
                        locations=[(y, x) for x, y in geom.coords],
                        color=color,
                        weight=5,
                        opacity=0.9,
                        popup=folium.Popup(popup_html, max_width=260),
                        tooltip=f"{street_val} ({status_val})",
                    ).add_to(nyc_map)
                elif geom.geom_type == "MultiLineString":
                    for line in geom.geoms:
                        folium.PolyLine(
                            locations=[(y, x) for x, y in line.coords],
                            color=color,
                            weight=5,
                            opacity=0.9,
                            popup=folium.Popup(popup_html, max_width=260),
                            tooltip=f"{street_val} ({status_val})",
                        ).add_to(nyc_map)
            except Exception:
                continue

    st_folium(nyc_map, width="100%", height=470, returned_objects=[])
    st.markdown("</div>", unsafe_allow_html=True)

with chart_col:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown("### Risk by Borough")
    if borough_col and not filtered.empty:
        borough_counts = filtered[borough_col].value_counts()
        st.bar_chart(borough_counts, height=260)
    else:
        st.info("No records match the current filters.")

    st.markdown("### Hazard Mix")
    if reason_col and not filtered.empty:
        hazard_counts = filtered[reason_col].value_counts()
        st.dataframe(
            hazard_counts.rename_axis("Hazard").reset_index(name="Count"),
            use_container_width=True,
            hide_index=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------
# Searchable Table + CSV Export
# ---------------------------------------------------------
st.markdown('<div class="section-card">', unsafe_allow_html=True)
top_bar_l, top_bar_r = st.columns([3, 1])
with top_bar_l:
    st.markdown("### Predicted Disruptions Table")
    search_term = st.text_input("Search by street, borough, or hazard", placeholder="e.g., FDR Drive, Flood, Brooklyn...")
with top_bar_r:
    st.markdown("<br>", unsafe_allow_html=True)
    csv_export = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Export CSV",
        data=csv_export,
        file_name="filtered_nyc_road_closures.csv",
        mime="text/csv",
        use_container_width=True,
    )

table_df = filtered.copy()
if search_term:
    mask = table_df.astype(str).apply(lambda col: col.str.contains(search_term, case=False, na=False)).any(axis=1)
    table_df = table_df[mask]

st.dataframe(table_df, use_container_width=True, hide_index=True)
st.markdown("</div>", unsafe_allow_html=True)
