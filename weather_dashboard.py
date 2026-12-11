"""
Weather dashboard with Streamlit.

Run:
    pip install streamlit requests pandas plotly
    streamlit run weather_dashboard.py

Data source: Open-Meteo (free, no API key needed) https://open-meteo.com
"""

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(page_title="Weather Dashboard", page_icon="🌦️", layout="wide")

# ---------------------------------------------------------------------------
# Regions available in the combo box (name -> latitude, longitude, map zoom)
# Add or remove entries freely.
# ---------------------------------------------------------------------------
REGIONS = {
    "Lima, Peru": (-12.0464, -77.0428, 8),
    "Cusco, Peru": (-13.5319, -71.9675, 8),
    "Buenos Aires, Argentina": (-34.6037, -58.3816, 8),
    "Mexico City, Mexico": (19.4326, -99.1332, 8),
    "New York, USA": (40.7128, -74.0060, 8),
    "London, UK": (51.5072, -0.1276, 8),
    "Madrid, Spain": (40.4168, -3.7038, 8),
    "Cairo, Egypt": (30.0444, 31.2357, 8),
    "Nairobi, Kenya": (-1.2921, 36.8219, 8),
    "Mumbai, India": (19.0760, 72.8777, 8),
    "Tokyo, Japan": (35.6762, 139.6503, 8),
    "Sydney, Australia": (-33.8688, 151.2093, 8),
}

API_URL = "https://api.open-meteo.com/v1/forecast"


@st.cache_data(ttl=600, show_spinner=False)
def fetch_weather(lat: float, lon: float, days: int):
    """Fetch current conditions and hourly forecast from Open-Meteo."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation",
        "hourly": "temperature_2m,relative_humidity_2m,precipitation",
        "forecast_days": days,
        "timezone": "auto",
    }
    r = requests.get(API_URL, params=params, timeout=15)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("Settings")
region = st.sidebar.selectbox("Select a region", list(REGIONS.keys()))
days = st.sidebar.slider("Forecast days", 1, 7, 3)

lat, lon, zoom = REGIONS[region]

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
st.title(f"🌦️ Weather in {region}")

try:
    with st.spinner("Loading weather data..."):
        data = fetch_weather(lat, lon, days)
except requests.RequestException as e:
    st.error(f"Could not retrieve weather data: {e}")
    st.stop()

current = data["current"]
units = data["current_units"]

hourly = pd.DataFrame(data["hourly"])
hourly["time"] = pd.to_datetime(hourly["time"])
hourly = hourly.rename(
    columns={
        "temperature_2m": "Temperature",
        "relative_humidity_2m": "Humidity",
        "precipitation": "Rain",
    }
)

# ---------------------------------------------------------------------------
# Current conditions (metrics)
# ---------------------------------------------------------------------------
c1, c2, c3 = st.columns(3)
c1.metric("🌡️ Temperature", f"{current['temperature_2m']} {units['temperature_2m']}")
c2.metric("🌧️ Rain (now)", f"{current['precipitation']} {units['precipitation']}")
c3.metric("💧 Humidity", f"{current['relative_humidity_2m']} {units['relative_humidity_2m']}")

st.caption(f"Last update: {current['time']} (local time of the region)")

st.divider()

# ---------------------------------------------------------------------------
# Map + charts
# ---------------------------------------------------------------------------
map_col, chart_col = st.columns([1, 2])

with map_col:
    st.subheader("📍 Map")
    st.map(
        pd.DataFrame({"lat": [lat], "lon": [lon]}),
        zoom=zoom,
        size=2000,
    )
    st.write(f"**Coordinates:** {lat:.4f}, {lon:.4f}")

with chart_col:
    tab_t, tab_r, tab_h = st.tabs(["🌡️ Temperature", "🌧️ Rain", "💧 Humidity"])

    with tab_t:
        fig = px.line(hourly, x="time", y="Temperature",
                      labels={"Temperature": f"Temperature ({units['temperature_2m']})", "time": ""})
        st.plotly_chart(fig, use_container_width=True)

    with tab_r:
        fig = px.bar(hourly, x="time", y="Rain",
                     labels={"Rain": f"Rain ({units['precipitation']})", "time": ""})
        st.plotly_chart(fig, use_container_width=True)

    with tab_h:
        fig = px.line(hourly, x="time", y="Humidity",
                      labels={"Humidity": f"Humidity ({units['relative_humidity_2m']})", "time": ""})
        fig.update_yaxes(range=[0, 100])
        st.plotly_chart(fig, use_container_width=True)

with st.expander("Show raw hourly data"):
    st.dataframe(hourly, use_container_width=True)
