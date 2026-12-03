"""
Sensor Temperature Dashboard
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Sensor Temperature Dashboard",
    page_icon=":material/thermostat:",
    layout="wide",
)

# Update the filename below to match the exact name of your uploaded CSV
DATA_PATH = Path(__file__).parent / "data" / "sensor_data.csv"


# ---------------------------------------------------------------------------
# 1. Load and prepare data
# ---------------------------------------------------------------------------
@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["Timestamp"])
    df["Sensor_ID"] = df["Sensor_ID"].astype(str)

    # Sort chronologically and add an hourly bucket for smoother trend charts
    df = df.sort_values("Timestamp")
    df["Hour"] = df["Timestamp"].dt.floor("h")
    return df


def filter_data(
    df: pd.DataFrame, sensors: list[str], start, end, exclude_outliers: bool
) -> pd.DataFrame:
    mask = df["Sensor_ID"].isin(sensors) & df["Timestamp"].between(
        pd.Timestamp(start), pd.Timestamp(end)
    )
    filtered = df[mask]

    if exclude_outliers:
        filtered = filtered[filtered["Temperature"].between(15, 35)]

    return filtered


def kpi_row(df: pd.DataFrame) -> None:
    avg_temp = df["Temperature"].mean() if not df.empty else 0
    min_temp = df["Temperature"].min() if not df.empty else 0
    max_temp = df["Temperature"].max() if not df.empty else 0
    readings = len(df)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Average Temp", f"{avg_temp:.2f} °C")
    c2.metric("Min Temp", f"{min_temp:.2f} °C")
    c3.metric("Max Temp", f"{max_temp:.2f} °C")
    c4.metric("Total Readings", f"{readings:,}")


# ---------------------------------------------------------------------------
# 2. Main App Layout & Sidebar Filters
# ---------------------------------------------------------------------------
df = load_data(DATA_PATH)

st.title("Sensor Temperature Dashboard")

with st.sidebar:
    st.header("Filters")
    all_sensors = sorted(df["Sensor_ID"].unique())
    selected_sensors = st.multiselect(
        "Sensor ID", options=all_sensors, default=all_sensors
    )

    min_ts = df["Timestamp"].min().to_pydatetime()
    max_ts = df["Timestamp"].max().to_pydatetime()
    time_range = st.slider(
        "Time Range",
        min_value=min_ts,
        max_value=max_ts,
        value=(min_ts, max_ts),
        format="MM-DD HH:mm",
    )

    exclude_outliers = st.checkbox(
        "Exclude extreme outliers (<15°C or >35°C)", value=False
    )

filtered_df = filter_data(
    df, selected_sensors, time_range[0], time_range[1], exclude_outliers
)

# Display KPIs
kpi_row(filtered_df)

# ---------------------------------------------------------------------------
# 3. Charts
# ---------------------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("Hourly Average Temperature by Sensor")
    hourly_df = (
        filtered_df.groupby(["Hour", "Sensor_ID"], as_index=False)["Temperature"]
        .mean()
    )
    fig_line = px.line(
        hourly_df,
        x="Hour",
        y="Temperature",
        color="Sensor_ID",
        markers=True,
        labels={"Temperature": "Avg Temp (°C)", "Hour": "Time"},
    )
    st.plotly_chart(fig_line, use_container_width=True)

with col2:
    st.subheader("Temperature Distribution by Sensor")
    fig_box = px.box(
        filtered_df,
        x="Sensor_ID",
        y="Temperature",
        color="Sensor_ID",
        labels={"Temperature": "Temp (°C)", "Sensor_ID": "Sensor ID"},
    )
    st.plotly_chart(fig_box, use_container_width=True)
