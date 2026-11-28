"""Mumbai AirWatch — Coverage and Missingness Profiling Engine.

Analyzes observation completeness, temporal coverage, missingness distributions,
and parameter availability across stations and temporal grains.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import duckdb
import polars as pl

# Exact column names in Parquet store
ANALYSIS_COLUMNS = [
    "pm25_ug_m3",
    "pm10_ug_m3",
    "no2_ug_m3",
    "so2_ug_m3",
    "co_mg_m3",
    "ozone_ug_m3",
    "no_ug_m3",
    "nox_ppb",
    "nh3_ug_m3",
    "at_deg_c",
    "rh_percent",
    "ws_m_s",
    "wd_deg",
    "rf_mm",
    "tot_rf_mm",
    "sr_w_m2",
    "bp_mm_hg",
    "benzene_ug_m3",
    "toluene_ug_m3",
    "eth_benzene_ug_m3",
    "mp_xylene_ug_m3",
]

KEY_POLLUTANTS = ["pm25_ug_m3", "pm10_ug_m3", "no2_ug_m3", "so2_ug_m3", "co_mg_m3", "ozone_ug_m3"]
METEOROLOGICAL_PARAMS = ["at_deg_c", "rh_percent", "ws_m_s", "wd_deg", "sr_w_m2", "bp_mm_hg"]

PARAM_METADATA = {
    "pm25_ug_m3": {"alias": "pm25", "label": "PM2.5", "unit": "µg/m³", "naaqs_24h": 60.0},
    "pm10_ug_m3": {"alias": "pm10", "label": "PM10", "unit": "µg/m³", "naaqs_24h": 100.0},
    "no2_ug_m3": {"alias": "no2", "label": "NO2", "unit": "µg/m³", "naaqs_24h": 80.0},
    "so2_ug_m3": {"alias": "so2", "label": "SO2", "unit": "µg/m³", "naaqs_24h": 80.0},
    "co_mg_m3": {"alias": "co", "label": "CO", "unit": "mg/m³", "naaqs_24h": 2.0},
    "ozone_ug_m3": {"alias": "ozone", "label": "O3", "unit": "µg/m³", "naaqs_24h": 100.0},
    "no_ug_m3": {"alias": "no", "label": "NO", "unit": "µg/m³", "naaqs_24h": None},
    "nox_ppb": {"alias": "nox", "label": "NOx", "unit": "ppb", "naaqs_24h": None},
    "nh3_ug_m3": {"alias": "nh3", "label": "NH3", "unit": "µg/m³", "naaqs_24h": 400.0},
    "at_deg_c": {"alias": "temp", "label": "Temperature", "unit": "°C", "naaqs_24h": None},
    "rh_percent": {"alias": "rh", "label": "Relative Humidity", "unit": "%", "naaqs_24h": None},
    "ws_m_s": {"alias": "ws", "label": "Wind Speed", "unit": "m/s", "naaqs_24h": None},
    "wd_deg": {"alias": "wd", "label": "Wind Direction", "unit": "°", "naaqs_24h": None},
    "rf_mm": {"alias": "rf", "label": "Rainfall", "unit": "mm", "naaqs_24h": None},
    "tot_rf_mm": {"alias": "tot_rf", "label": "Total Rainfall", "unit": "mm", "naaqs_24h": None},
    "sr_w_m2": {"alias": "sr", "label": "Solar Radiation", "unit": "W/m²", "naaqs_24h": None},
    "bp_mm_hg": {"alias": "bp", "label": "Barometric Pressure", "unit": "mmHg", "naaqs_24h": None},
    "benzene_ug_m3": {"alias": "benzene", "label": "Benzene", "unit": "µg/m³", "naaqs_24h": 5.0},
    "toluene_ug_m3": {"alias": "toluene", "label": "Toluene", "unit": "µg/m³", "naaqs_24h": None},
    "eth_benzene_ug_m3": {"alias": "eth_benzene", "label": "Ethylbenzene", "unit": "µg/m³", "naaqs_24h": None},
    "mp_xylene_ug_m3": {"alias": "mp_xylene", "label": "MP-Xylene", "unit": "µg/m³", "naaqs_24h": None},
}


def compute_station_coverage(
    observations_path: str | Path,
    con: duckdb.DuckDBPyConnection | None = None,
) -> dict[str, Any]:
    """Compute overall coverage metrics for all stations from Parquet observations."""
    close_con = False
    if con is None:
        con = duckdb.connect()
        close_con = True

    obs_str = str(observations_path).replace("\\", "/")
    if not obs_str.endswith("*.parquet") and not obs_str.endswith(".parquet"):
        obs_str = f"{obs_str}/*/*/*.parquet"

    # Single-scan aggregation for all stations and all parameters
    param_counts = [f"count({col}) AS cnt_{col}" for col in ANALYSIS_COLUMNS]

    query = f"""
        SELECT 
            station_id,
            arbitrary(station_name) as station_name,
            count(*) as total_observed_intervals,
            min(timestamp_local)::VARCHAR as min_timestamp,
            max(timestamp_local)::VARCHAR as max_timestamp,
            count(DISTINCT strftime(timestamp_local, '%Y-%m-%d')) as distinct_days,
            {', '.join(param_counts)}
        FROM read_parquet('{obs_str}')
        GROUP BY station_id
        ORDER BY station_id
    """
    cur = con.cursor()
    station_rows = cur.execute(query).fetchall()

    results = {}
    expected_intervals = 70176  # 366*96 in 2024 + 365*96 in 2025

    for row in station_rows:
        st_id = row[0]
        st_name = row[1]
        obs_count = row[2]
        min_ts = row[3]
        max_ts = row[4]
        dist_days = row[5]

        comp_pct = round((obs_count / expected_intervals) * 100.0, 3)

        param_metrics = {}
        for idx, col in enumerate(ANALYSIS_COLUMNS):
            valid_cnt = row[6 + idx]
            valid_pct = round(valid_cnt * 100.0 / obs_count, 2)
            missing_cnt = obs_count - valid_cnt
            missing_pct = round(100.0 - valid_pct, 2)
            meta = PARAM_METADATA.get(col, {})
            param_metrics[col] = {
                "alias": meta.get("alias", col),
                "label": meta.get("label", col),
                "unit": meta.get("unit", ""),
                "valid_intervals": valid_cnt,
                "valid_pct": valid_pct,
                "missing_intervals": missing_cnt,
                "missing_pct": missing_pct,
            }

        results[st_id] = {
            "station_id": st_id,
            "station_name": st_name,
            "total_expected_intervals": expected_intervals,
            "total_observed_intervals": obs_count,
            "temporal_completeness_pct": comp_pct,
            "start_timestamp": min_ts,
            "end_timestamp": max_ts,
            "distinct_days": dist_days,
            "parameters": param_metrics,
        }

    cur.close()
    if close_con:
        con.close()

    return results


def compute_monthly_missingness(
    observations_path: str | Path,
    con: duckdb.DuckDBPyConnection | None = None,
) -> pl.DataFrame:
    """Compute monthly missingness percentages for key parameters across all stations."""
    close_con = False
    if con is None:
        con = duckdb.connect()
        close_con = True

    obs_str = str(observations_path).replace("\\", "/")
    if not obs_str.endswith("*.parquet") and not obs_str.endswith(".parquet"):
        obs_str = f"{obs_str}/*/*/*.parquet"

    metric_cols = [
        f"round((count(*) - count({p})) * 100.0 / count(*), 2) as {p}_missing_pct"
        for p in ANALYSIS_COLUMNS
    ]

    query = f"""
        SELECT 
            station_id,
            arbitrary(station_name) as station_name,
            year(timestamp_local) as year,
            month(timestamp_local) as month,
            count(*) as total_intervals,
            {', '.join(metric_cols)}
        FROM read_parquet('{obs_str}')
        GROUP BY station_id, year(timestamp_local), month(timestamp_local)
        ORDER BY station_id, year, month
    """
    cur = con.cursor()
    arrow_table = cur.execute(query).to_arrow_table()
    df = pl.from_arrow(arrow_table)
    cur.close()

    if close_con:
        con.close()

    return df


def generate_coverage_matrix(station_coverage_dict: dict[str, Any]) -> pl.DataFrame:
    """Generate a clean 2D parameter availability matrix table across stations."""
    rows = []
    for st_id, data in station_coverage_dict.items():
        st_name = data["station_name"]
        row = {"station_id": st_id, "station_name": st_name}
        for col, metrics in data["parameters"].items():
            row[f"{col}_avail_pct"] = metrics["valid_pct"]
        rows.append(row)
    return pl.DataFrame(rows)
