"""Mumbai AirWatch — Pollution Episode Review & Evidence Intelligence Product.

A decision-support application for environmental analysts, sustainability consultants,
and regulatory review teams to audit candidate air pollution episodes, quantify sensor-quality
sensitivity, and evaluate regional meteorological dispersion context.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import polars as pl
import streamlit as st

from src.app.data_service import (
    NAAQS_THRESHOLDS,
    calculate_case_robustness_metrics,
    get_default_workspace,
    load_daily_dataset,
    load_episode_observations,
    load_era5_hourly_window,
    load_events_df,
    load_review_ledger,
    load_station_weather_audit,
)
from src.app.export import (
    generate_html_dossier,
    generate_markdown_dossier,
)

# Page configuration
st.set_page_config(
    page_title="Mumbai AirWatch — Episode Review & Evidence Intelligence",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Style tweaks
st.markdown("""
<style>
    .metric-card {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 13px;
        font-weight: 600;
    }
    .badge-sensitive { background-color: #fee2e2; color: #b91c1c; }
    .badge-stagnant { background-color: #fef3c7; color: #b45309; }
    .badge-investigate { background-color: #ffedd5; color: #c2410c; }
    .badge-robust { background-color: #dbeafe; color: #1d4ed8; }
    .badge-insufficient { background-color: #f1f5f9; color: #475569; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Data Loading & Caching
# ---------------------------------------------------------------------------

@st.cache_data
def get_cached_review_ledger():
    return load_review_ledger()

@st.cache_data
def get_cached_events():
    return load_events_df()

@st.cache_data
def get_cached_daily():
    return load_daily_dataset()

@st.cache_data
def get_cached_weather_audit():
    return load_station_weather_audit()

workspace_root = get_default_workspace()

try:
    ledger_df = get_cached_review_ledger()
    events_df = get_cached_events()
    daily_df = get_cached_daily()
    weather_audit_df = get_cached_weather_audit()
except Exception as e:
    st.error(f"Error initializing data service: {e}")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar & Filters
# ---------------------------------------------------------------------------

st.sidebar.title("🔬 Mumbai AirWatch")
st.sidebar.caption("Evidence-Driven Decision Support System")

st.sidebar.markdown("---")
st.sidebar.subheader("Filter Review Queue")

# Station Filter
station_options = ["All Stations"] + sorted(ledger_df["station_name"].unique().to_list())
selected_station = st.sidebar.selectbox("Monitoring Station", station_options)

# Pollutant Filter
pollutant_options = ["All Pollutants", "PM2.5 (pm25_ug_m3)", "PM10 (pm10_ug_m3)"]
selected_pollutant = st.sidebar.selectbox("Pollutant Parameter", pollutant_options)

# Primary Review Disposition Filter
disposition_options = [
    "All Primary Dispositions",
    "Reference-level finding remains elevated under both tested scenarios",
    "Screening result sensitive to flagged measurements",
    "Further investigation required (regional stagnation screen not met)",
]
selected_disposition = st.sidebar.selectbox("Primary Review Disposition", disposition_options)

# Secondary Context Flag Filter
context_options = [
    "All Secondary Contexts",
    "Regional low-dispersion indicators available",
    "Regional stagnation screen not met",
    "Overlaps documented quality event",
    "Screening outcome changes under sensitivity",
    "Regional meteorology available",
    "Regional meteorology unavailable",
]
selected_context = st.sidebar.selectbox("Secondary Evidence / Context Flag", context_options)

# Year Filter
selected_year = st.sidebar.selectbox("Observation Year", ["All Years", "2024", "2025"])

# Duration Slider
min_duration = st.sidebar.slider("Minimum Duration (Days)", min_value=1, max_value=32, value=1)

# Apply Filters
filtered_ledger = ledger_df

if selected_station != "All Stations":
    filtered_ledger = filtered_ledger.filter(pl.col("station_name") == selected_station)

if selected_pollutant != "All Pollutants":
    param_key = "pm25_ug_m3" if "PM2.5" in selected_pollutant else "pm10_ug_m3"
    filtered_ledger = filtered_ledger.filter(pl.col("parameter") == param_key)

if selected_disposition != "All Primary Dispositions":
    filtered_ledger = filtered_ledger.filter(pl.col("primary_review_disposition") == selected_disposition)

if selected_context != "All Secondary Contexts":
    if selected_context == "Regional low-dispersion indicators available":
        filtered_ledger = filtered_ledger.filter(pl.col("regional_low_dispersion_flag") == True)
    elif selected_context == "Regional stagnation screen not met":
        filtered_ledger = filtered_ledger.filter(pl.col("regional_stagnation_not_met_flag") == True)
    elif selected_context == "Overlaps documented quality event":
        filtered_ledger = filtered_ledger.filter(pl.col("candidate_overlaps_quality_event_flag") == True)
    elif selected_context == "Screening outcome changes under sensitivity":
        filtered_ledger = filtered_ledger.filter(pl.col("screening_outcome_changes_flag") == True)
    elif selected_context == "Regional meteorology available":
        filtered_ledger = filtered_ledger.filter(pl.col("meteorological_data_available_flag") == True)
    elif selected_context == "Regional meteorology unavailable":
        filtered_ledger = filtered_ledger.filter(pl.col("meteorological_data_unavailable_flag") == True)

if selected_year != "All Years":
    filtered_ledger = filtered_ledger.filter(pl.col("start_date").str.slice(0, 4) == selected_year)

filtered_ledger = filtered_ledger.filter(pl.col("duration_days") >= min_duration)

# Sidebar System Integrity & Scope Badges
st.sidebar.markdown("---")
st.sidebar.markdown("""
**System Scope & Protocol:**
- **3 MPCB Stations:** BKC (`site_5810`), Borivali E (`site_5113`), Mulund W (`site_5413`).
- **210,528 continuous observations** (15-min intervals, 2024–2025).
- **CPCB 24-hr Screening Reference:** PM2.5 = 60 µg/m³, PM10 = 100 µg/m³.
- **Zero-Imputation Contract:** Missing intervals preserved as nulls.
- **Regional ERA5 Scale:** ~31 km grid reanalysis.
""")

# ---------------------------------------------------------------------------
# Header & Operational Metrics
# ---------------------------------------------------------------------------

st.title("Mumbai AirWatch — Pollution Episode Review & Evidence Intelligence")
st.markdown("""
This decision-support tool prioritizes candidate air-pollution episodes for environmental analysts,
auditing data completeness, testing quality sensitivity against hardware sensor artifacts, and integrating
regional ECMWF ERA5 atmospheric dispersion context.
""")

# KPI Metrics Row
col1, col2, col3, col4, col5 = st.columns(5)
total_candidates = len(ledger_df)
elevated_both_cases = len(ledger_df.filter(pl.col("primary_review_disposition") == "Reference-level finding remains elevated under both tested scenarios"))
sensitive_cases = len(ledger_df.filter(pl.col("primary_review_disposition") == "Screening result sensitive to flagged measurements"))
stagnation_not_met_cases = len(ledger_df.filter(pl.col("primary_review_disposition") == "Further investigation required (regional stagnation screen not met)"))
low_disp_cases = len(ledger_df.filter(pl.col("regional_low_dispersion_flag") == True))
queue_active = len(filtered_ledger)

with col1:
    st.metric("Total Candidate Episodes", total_candidates)
with col2:
    st.metric("Elevated Both Scenarios", elevated_both_cases, help="Daily mean remains above reference under both tested scenarios")
with col3:
    st.metric("Sensitive to Flags", sensitive_cases, help="Affected by hardware saturation or flatlines")
with col4:
    st.metric("Further Investigation", stagnation_not_met_cases, help="Elevated PM coinciding with regional conditions that did not meet the configured stagnation screen")
with col5:
    st.metric("Low-Dispersion Indicators", low_disp_cases, help="Coincides with shallow BLH and calm winds")

st.markdown("---")

# ---------------------------------------------------------------------------
# Tabs Navigation
# ---------------------------------------------------------------------------

tab_queue, tab_dossier, tab_sensitivity, tab_met, tab_export, tab_completeness = st.tabs([
    "📋 Area A: Review Queue",
    "🔍 Area B: Episode Evidence Dossier",
    "⚖️ Area C: Robustness & Sensitivity",
    "🌤️ Area D: Regional Meteorology Context",
    "📄 Area E: Evidence Export",
    "📊 Daily Completeness Inspector",
])

# ---------------------------------------------------------------------------
# TAB 1: Area A — Review Queue
# ---------------------------------------------------------------------------

with tab_queue:
    st.subheader(f"Candidate Episodes Review Queue ({len(filtered_ledger)} Cases)")
    
    if len(filtered_ledger) == 0:
        st.warning("No candidate episodes match the selected filter combination.")
    else:
        # Display Table
        display_df = filtered_ledger.select([
            pl.col("episode_id").alias("Case ID"),
            pl.col("station_name").alias("Monitoring Station"),
            pl.col("parameter").alias("Pollutant"),
            pl.col("start_date").alias("Start Date"),
            pl.col("end_date").alias("End Date"),
            pl.col("duration_days").alias("Duration (Days)"),
            pl.col("mean_value").round(1).alias("Baseline Mean (µg/m³)"),
            pl.col("peak_value").round(1).alias("Peak (µg/m³)"),
            pl.col("primary_review_disposition").alias("Primary Review Disposition"),
            pl.col("regional_low_dispersion_flag").alias("Low-Dispersion Indicator"),
            pl.col("suggested_analyst_action").alias("Suggested Analyst Action"),
        ])
        st.dataframe(display_df.to_pandas(), use_container_width=True, height=360)

        # Download Queue as CSV
        csv_bytes = filtered_ledger.write_csv().encode("utf-8")
        st.download_button(
            label="📥 Export Filtered Queue (CSV)",
            data=csv_bytes,
            file_name="mumbai_airwatch_review_queue.csv",
            mime="text/csv",
        )

# Select Case to inspect across Dossier tabs
all_case_ids = ledger_df["episode_id"].to_list()
active_case_ids = filtered_ledger["episode_id"].to_list() if len(filtered_ledger) > 0 else all_case_ids

# Pre-select Mulund West saturation case if present in queue, otherwise first
default_index = 0
for idx, cid in enumerate(active_case_ids):
    if "site_5413-pm10-20240603" in cid:
        default_index = idx
        break

selected_case_id = st.selectbox(
    "Select Episode to inspect in Evidence Dossier:",
    options=active_case_ids,
    index=default_index,
    format_func=lambda x: f"{x} | {ledger_df.filter(pl.col('episode_id') == x)['station_name'][0]} | {ledger_df.filter(pl.col('episode_id') == x)['parameter'][0]} ({ledger_df.filter(pl.col('episode_id') == x)['start_date'][0]} to {ledger_df.filter(pl.col('episode_id') == x)['end_date'][0]}) [{ledger_df.filter(pl.col('episode_id') == x)['primary_review_disposition'][0]}]"
)

# Fetch Case Data
case_record_df = ledger_df.filter(pl.col("episode_id") == selected_case_id)
case_record = case_record_df.to_dicts()[0] if len(case_record_df) > 0 else {}

st_id = case_record.get("station_id", "")
param = case_record.get("parameter", "")
start_dt = case_record.get("start_date", "")
end_dt = case_record.get("end_date", "")
ref_limit = case_record.get("reference_limit", 60.0)

# Load 15-min observations for this case
obs_df = load_episode_observations(st_id, param, start_dt, end_dt, workspace_root)
robustness_metrics = calculate_case_robustness_metrics(obs_df, ref_limit)

# Load ERA5 weather window
era5_df = load_era5_hourly_window(start_dt, end_dt, workspace_root)

# Overlapping Events
overlapping_events_df = events_df.filter(
    (pl.col("station_id") == st_id) &
    (pl.col("parameter") == param) &
    (pl.col("issue_type").is_in(["saturation_candidate", "flatline_candidate"])) &
    (pl.col("start_timestamp_local").str.slice(0, 10) <= end_dt) &
    (pl.col("end_timestamp_local").str.slice(0, 10) >= start_dt)
)
overlapping_events = overlapping_events_df.to_dicts()

# ERA5 summary stats
era5_stats = {
    "avg_blh": case_record.get("avg_blh_m"),
    "min_blh": case_record.get("min_blh_m"),
    "avg_ws": case_record.get("avg_ws_ms"),
    "min_ws": round(float(era5_df["wind_speed_10m_ms"].min()), 2) if len(era5_df) > 0 and "wind_speed_10m_ms" in era5_df.columns else None,
    "avg_vent": case_record.get("avg_ventilation_m2s"),
    "min_vent": round(float(era5_df["ventilation_coefficient_m2s"].min()), 1) if len(era5_df) > 0 and "ventilation_coefficient_m2s" in era5_df.columns and era5_df["ventilation_coefficient_m2s"].drop_nulls().len() > 0 else None,
    "avg_temp": round(float(era5_df["temperature_2m_c"].mean()), 1) if len(era5_df) > 0 and "temperature_2m_c" in era5_df.columns else None,
    "min_temp": round(float(era5_df["temperature_2m_c"].min()), 1) if len(era5_df) > 0 and "temperature_2m_c" in era5_df.columns else None,
    "avg_rh": round(float(era5_df["relative_humidity_2m_pct"].mean()), 1) if len(era5_df) > 0 and "relative_humidity_2m_pct" in era5_df.columns else None,
    "min_rh": round(float(era5_df["relative_humidity_2m_pct"].min()), 1) if len(era5_df) > 0 and "relative_humidity_2m_pct" in era5_df.columns else None,
}

# ---------------------------------------------------------------------------
# TAB 2: Area B — Episode Evidence Dossier
# ---------------------------------------------------------------------------

with tab_dossier:
    st.subheader(f"Case Evidence Dossier: `{selected_case_id}`")
    
    # Header cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"**Station:** {case_record.get('station_name')}")
        st.markdown(f"**Pollutant:** `{param}`")
    with c2:
        st.markdown(f"**Window:** {start_dt} to {end_dt}")
        st.markdown(f"**Duration:** {case_record.get('duration_days')} day(s)")
    with c3:
        st.markdown(f"**CPCB 24-hr Ref:** `{ref_limit} µg/m³`")
        st.markdown(f"**Peak Observed:** `{case_record.get('peak_value')} µg/m³`")
    with c4:
        cat = case_record.get('primary_review_disposition', case_record.get('review_category'))
        st.markdown(f"**Primary Disposition:** `{cat}`")
        st.markdown(f"**Dispersion State:** `{case_record.get('dispersion_classification')}`")

    # Analyst Recommendation Callout
    st.info(f"**Analyst Determination / Suggested Action:**\n\n{case_record.get('suggested_analyst_action')}\n\n*Context:* {case_record.get('priority_shift_reason')}")

    # Plotly 15-Minute Time Series
    st.markdown("#### High-Resolution 15-Minute Observation Time Series")
    if len(obs_df) > 0:
        pdf = obs_df.to_pandas()
        
        fig = go.Figure()

        # Baseline series
        fig.add_trace(go.Scatter(
            x=pdf["timestamp_local"],
            y=pdf["baseline_value"],
            mode="lines+markers",
            name="Baseline Readings (Scenario A)",
            line=dict(color="#94a3b8", width=1.5),
            marker=dict(size=4),
        ))

        # Filtered series (overlay)
        fig.add_trace(go.Scatter(
            x=pdf["timestamp_local"],
            y=pdf["filtered_value"],
            mode="lines+markers",
            name="Quality-Filtered (Scenario B)",
            line=dict(color="#2563eb", width=2),
            marker=dict(size=4),
        ))

        # Flagged points (saturation / flatlines)
        flagged_points = pdf[pdf["quality_flag"].notnull()]
        if not flagged_points.empty:
            fig.add_trace(go.Scatter(
                x=flagged_points["timestamp_local"],
                y=flagged_points["baseline_value"],
                mode="markers",
                name="Flagged Hardware Artifact",
                marker=dict(color="#dc2626", size=9, symbol="x"),
            ))

        # Reference Threshold Line
        fig.add_hline(
            y=ref_limit,
            line_dash="dash",
            line_color="#dc2626",
            annotation_text=f"CPCB 24-hr Reference ({ref_limit} µg/m³)",
            annotation_position="top right",
        )

        fig.update_layout(
            title=f"{case_record.get('station_name')} — {param} Concentrations across Episode Window",
            xaxis_title="Local Timestamp (IST)",
            yaxis_title=f"Concentration (µg/m³)",
            template="plotly_white",
            height=420,
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No 15-minute observations found for this episode window.")

    # Overlapping sensor reliability events table
    st.markdown("#### Overlapping Sensor Reliability Events Audit Trail")
    if overlapping_events:
        st.dataframe(overlapping_events_df.to_pandas(), use_container_width=True)
    else:
        st.success("✅ No sensor reliability events (flatlines or saturation candidates) flagged during this episode.")

# ---------------------------------------------------------------------------
# TAB 3: Area C — Robustness & Sensitivity
# ---------------------------------------------------------------------------

with tab_sensitivity:
    st.subheader("Area C: Robustness & Quality Sensitivity Analysis")
    st.markdown("""
    Evaluates whether candidate pollution findings change when suspicious measurements
    (hardware saturation candidates and sensor flatlines) are excluded under the zero-imputation contract.
    """)

    r1, r2, r3, r4 = st.columns(4)
    with r1:
        st.metric("Baseline Mean (Scenario A)", f"{robustness_metrics['baseline_mean']} µg/m³")
    with r2:
        st.metric("Quality-Filtered Mean (Scenario B)", f"{robustness_metrics['filtered_mean']} µg/m³")
    with r3:
        st.metric("Mean Shift (Δ µ)", f"{robustness_metrics['delta_mean']} µg/m³")
    with r4:
        st.metric("Flagged Intervals Excluded", f"{robustness_metrics['flagged_intervals_count']} ({robustness_metrics['flagged_intervals_pct']}%)")

    # Comparison Matrix
    st.markdown("#### Scenario Screening Comparison")
    scenario_comparison_data = [
        {
            "Metric": "Scenario A (Baseline / Unfiltered)",
            "Mean Concentration": f"{robustness_metrics['baseline_mean']} µg/m³",
            "Valid Intervals": f"{robustness_metrics['valid_baseline_intervals']} / {robustness_metrics['total_intervals']}",
            "Screening Outcome": "Exceeds CPCB Reference Level" if robustness_metrics["baseline_exceedance"] else "Within Reference Level",
        },
        {
            "Metric": "Scenario B (Quality-Filtered)",
            "Mean Concentration": f"{robustness_metrics['filtered_mean']} µg/m³",
            "Valid Intervals": f"{robustness_metrics['valid_filtered_intervals']} / {robustness_metrics['total_intervals']}",
            "Screening Outcome": "Exceeds CPCB Reference Level" if robustness_metrics["filtered_exceedance"] else "Within Reference Level",
        },
    ]
    st.table(scenario_comparison_data)

    st.markdown(f"**Interpretation Finding:** `{robustness_metrics['interpretation_shift']}`")

    st.info("""
    **Operational Interpretation Rules:**
    1. **Reference-level finding remains elevated under both tested scenarios:** The daily mean remains above reference even after excluding flagged readings. Confirm measurement validity, coverage and applicable assessment requirements before drawing a formal regulatory conclusion.
    2. **Screening result sensitive to flagged measurements:** When exclusion of saturation spikes drops the mean below reference or contracts episode duration. The true ambient concentration remains unresolved without independent measurement evidence.
    3. **Precautionary Principle:** A sensitivity drop does not prove false exceedance; secondary monitor confirmation and physical inspection are recommended.
    """)

# ---------------------------------------------------------------------------
# TAB 4: Area D — Regional Meteorology Context
# ---------------------------------------------------------------------------

with tab_met:
    st.subheader("Area D: Regional Meteorological Dispersion Context (ECMWF ERA5)")
    st.markdown("""
    Provides regional atmospheric mixing depth and horizontal ventilation context to explain whether
    pollutant accumulation is concordant with atmospheric stagnation or requires localized source investigation.
    """)

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Boundary Layer Height (BLH)", f"{era5_stats['avg_blh'] or 'N/A'} m", help="Average vertical mixing depth")
    with m2:
        st.metric("10m Wind Speed", f"{era5_stats['avg_ws'] or 'N/A'} m/s", help="Average horizontal wind velocity")
    with m3:
        st.metric("Ventilation Coefficient", f"{era5_stats['avg_vent'] or 'N/A'} m²/s", help="BLH × Wind Speed dispersion capacity")
    with m4:
        st.metric("Dispersion State", case_record.get("dispersion_classification", "UNKNOWN"))

    if len(era5_df) > 0 and "boundary_layer_height_m" in era5_df.columns:
        epdf = era5_df.to_pandas()
        
        # Dual-axis meteorological plot
        fig_met = make_subplots(specs=[[{"secondary_y": True}]])

        # BLH trace
        fig_met.add_trace(
            go.Scatter(
                x=epdf["timestamp_local"],
                y=epdf["boundary_layer_height_m"],
                name="Boundary Layer Height (m)",
                line=dict(color="#f59e0b", width=2),
                fill="tozeroy",
                fillcolor="rgba(245, 158, 11, 0.1)",
            ),
            secondary_y=False,
        )

        # Wind Speed trace
        fig_met.add_trace(
            go.Scatter(
                x=epdf["timestamp_local"],
                y=epdf["wind_speed_10m_ms"],
                name="10m Wind Speed (m/s)",
                line=dict(color="#06b6d4", width=2, dash="dot"),
            ),
            secondary_y=True,
        )

        fig_met.update_layout(
            title=f"ECMWF ERA5 Hourly Dispersion Profile ({start_dt} to {end_dt})",
            xaxis_title="Local Timestamp (IST)",
            template="plotly_white",
            height=380,
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        fig_met.update_yaxes(title_text="Boundary Layer Height (m)", secondary_y=False)
        fig_met.update_yaxes(title_text="Wind Speed (m/s)", secondary_y=True)

        st.plotly_chart(fig_met, use_container_width=True)

    # Scientific and Spatial Caveats Callout Box
    st.warning("""
    **Mandatory Scientific & Spatial Caveats:**
    - **Mesoscale Grid Scale (~31 km):** ECMWF ERA5 reanalysis spans a ~31 km grid cell over the Mumbai urban peninsula. The three stations (BKC, Borivali East, Mulund West) are 11–18 km apart and share regional air-basin atmospheric dispersion indicators. ERA5 does not resolve localized microclimates, street canyons, or specific industrial plumes, and must not be presented as independent local station weather measurements.
    - **Atmospheric Stagnation vs Inversions:** Stagnant dispersion regimes are defined by shallow boundary layer height ($h_{PBL} < 400$ m) and calm winds ($U_{10} < 2.2$ m/s). This indicates coincidence with regional indicators consistent with reduced dispersion, not a verified temperature inversion ($dT/dz > 0$), which requires vertical radiosonde soundings.
    - **Station Weather Sensors:** Ground-level weather sensors at monitoring stations exhibited data-quality issues (e.g. Borivali anemometer unit scale discrepancy, Mulund rain sensor flatlines). External ECMWF ERA5 is utilized as the primary, consistent benchmark for regional dispersion context.
    """)

# ---------------------------------------------------------------------------
# TAB 5: Area E — Evidence Export
# ---------------------------------------------------------------------------

with tab_export:
    st.subheader("Area E: Case Dossier Export & Evidence Generation")
    st.markdown("""
    Generate and download complete, defensible case dossiers containing the entire audit trail,
    quality sensitivity metrics, ERA5 dispersion context, and analyst recommendations.
    """)

    md_dossier = generate_markdown_dossier(case_record, robustness_metrics, overlapping_events, era5_stats)
    html_dossier = generate_html_dossier(case_record, robustness_metrics, overlapping_events, era5_stats)

    dcol1, dcol2 = st.columns(2)
    with dcol1:
        st.download_button(
            label="📥 Download Evidence Dossier (Markdown .md)",
            data=md_dossier.encode("utf-8"),
            file_name=f"{selected_case_id}_evidence_dossier.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with dcol2:
        st.download_button(
            label="🌐 Download Standalone Evidence Dossier (HTML .html)",
            data=html_dossier.encode("utf-8"),
            file_name=f"{selected_case_id}_evidence_dossier.html",
            mime="text/html",
            use_container_width=True,
        )

    st.markdown("#### Dossier Preview")
    with st.expander("Preview Markdown Dossier", expanded=True):
        st.markdown(md_dossier)

# ---------------------------------------------------------------------------
# TAB 6: Daily Completeness & Screening Inspector
# ---------------------------------------------------------------------------

with tab_completeness:
    st.subheader("Daily Data Completeness & Screening Inspector")
    st.markdown("""
    Demonstrates the daily completeness diagnostic under the zero-imputation contract.
    **Project-defined daily completeness screen:** at least 72 of 96 expected 15-minute readings (75%).
    Station-days falling below this threshold (442 quarantined station-days across 2024–2025) are excluded 
    from candidate episode assembly to prevent sampling bias. This analytical eligibility screen is 
    explicitly distinct from statutory regulatory compliance requirements.
    """)

    ic1, ic2, ic3 = st.columns(3)
    with ic1:
        insp_station = st.selectbox(
            "Select Station",
            ["Bandra Kurla Complex (site_5810)", "Borivali East (site_5113)", "Mulund West (site_5413)"],
            key="insp_st"
        )
        insp_st_id = "site_5810" if "site_5810" in insp_station else ("site_5113" if "site_5113" in insp_station else "site_5413")
    with ic2:
        insp_param = st.selectbox("Select Parameter", ["pm25_ug_m3", "pm10_ug_m3"], key="insp_p")
    with ic3:
        # Pre-select known missing day (e.g. at Mulund West or Borivali East)
        insp_date = st.text_input("Enter Date (YYYY-MM-DD)", value="2024-06-03", key="insp_d")

    # Load 15-min intervals for that day
    day_obs = load_episode_observations(insp_st_id, insp_param, insp_date, insp_date, workspace_root)
    valid_count = len(day_obs.filter(pl.col("baseline_value").is_not_null())) if len(day_obs) > 0 else 0
    total_count = 96  # 24 hours * 4 intervals
    completeness_pct = round(valid_count * 100.0 / total_count, 1)
    is_sufficient = valid_count >= 72

    c_col1, c_col2, c_col3 = st.columns(3)
    with c_col1:
        st.metric("Valid Daily Observations", f"{valid_count} / {total_count}")
    with c_col2:
        st.metric("Daily Completeness %", f"{completeness_pct}%")
    with c_col3:
        if is_sufficient:
            st.success("✅ Sufficient Data for Screening (≥ 75%)")
        else:
            st.error("⚠️ Insufficient data for reliable screening (< 75%)")

    st.markdown(f"""
    **Screening Status:**
    - Required minimum: **72 valid intervals** (75.0% completeness).
    - Recorded intervals on `{insp_date}`: **{valid_count} valid intervals** ({completeness_pct}%).
    - Protocol Decision: {'**Eligible for daily reference screening** under project completeness protocol.' if is_sufficient else '**Quarantined under project completeness protocol.** Record excluded from episode candidate assembly due to insufficient daily coverage (<72 intervals).'}
    """)
