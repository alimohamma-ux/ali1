import os
import folium
import pandas as pd
import streamlit as st
from shapely import wkt
from streamlit_folium import st_folium

st.set_page_config(page_title="Weather to Road | NYC", layout="wide")
st.title("🌦️ Weather to Road — NYC Road Closures")

@st.cache_data
def load_data():
    csv_path = "final_nyc_road_closures_predictions.csv"
    if os.path.exists(csv_path):
        return pd.read_csv(csv_path), False

    mock = pd.DataFrame({
        "street_name": [
            "FDR Drive (E 23rd St)",
            "Belt Pkwy (Sheepshead Bay)",
            "Grand Central Pkwy",
            "Major Deegan Expy",
            "Hylan Blvd",
        ],
        "borough": ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"],
        "status": ["CLOSED", "CLOSED", "CAUTION", "CAUTION", "CLOSED"],
        "reason": ["Flood", "Flood", "Snow/Ice", "Snow/Ice", "Flood"],
        "forecast_hours": [6, 12, 24, 36, 48],
        "the_geom": [
            "POINT (-73.9742 40.7359)",
            "POINT (-73.9496 40.5855)",
            "POINT (-73.8448 40.7505)",
            "POINT (-73.9249 40.8225)",
            "POINT (-74.0955 40.5681)",
        ],
    })
    return mock, True

df, is_mock = load_data()
if is_mock:
    st.info("يتم عرض بيانات وهمية (Mock) لعدم وجود ملف final_nyc_road_closures_predictions.csv في المستودع.")

st.sidebar.header("الفلاتر")
boroughs = sorted(df["borough"].dropna().unique().tolist())
sel_boroughs = st.sidebar.multiselect("المنطقة (Borough)", boroughs, default=boroughs)

statuses = sorted(df["status"].dropna().unique().tolist())
sel_statuses = st.sidebar.multiselect("الحالة (Status)", statuses, default=statuses)

max_hours = st.sidebar.slider("المدى الزمني (ساعات)", 6, 48, 48, step=6)

filtered = df[
    df["borough"].isin(sel_boroughs)
    & df["status"].isin(sel_statuses)
    & (df["forecast_hours"] <= max_hours)
]

c1, c2, c3 = st.columns(3)
c1.metric("CLOSED", int((filtered["status"].str.upper() == "CLOSED").sum()))
c2.metric("CAUTION", int((filtered["status"].str.upper() == "CAUTION").sum()))
c3.metric("السبب الأبرز", filtered["reason"].mode()[0] if not filtered.empty else "لا يوجد")

nyc_map = folium.Map(location=[40.7128, -74.0060], zoom_start=11, tiles="CartoDB positron")

for _, row in filtered.iterrows():
    status = str(row["status"]).upper()
    color = "red" if status == "CLOSED" else "orange"
    popup_txt = f"{row['street_name']} | {status} | {row['reason']}"
    try:
        geom = wkt.loads(str(row["the_geom"]))
        if geom.geom_type == "Point":
            folium.CircleMarker(
                location=[geom.y, geom.x],
                radius=8,
                color=color,
                fill=True,
                fill_color=color,
                popup=popup_txt,
            ).add_to(nyc_map)
        elif geom.geom_type == "LineString":
            folium.PolyLine(
                locations=[(y, x) for x, y in geom.coords],
                color=color,
                weight=5,
                popup=popup_txt,
            ).add_to(nyc_map)
    except Exception:
        continue

st_folium(nyc_map, width="100%", height=480, returned_objects=[])

query = st.text_input("بحث في الجدول", "")
table = filtered
if query:
    mask = table.astype(str).apply(lambda col: col.str.contains(query, case=False, na=False)).any(axis=1)
    table = table[mask]
st.dataframe(table, use_container_width=True, hide_index=True)
