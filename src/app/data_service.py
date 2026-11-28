"""Mumbai AirWatch — Application Data Service.

Provides efficient, cached data retrieval from DuckDB and Parquet storage
for the Pollution Episode Review & Evidence Intelligence application.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb
import polars as pl

NAAQS_THRESHOLDS = {
    "pm25_ug_m3": 60.0,
    "pm10_ug_m3": 100.0,
}


def get_default_workspace() -> Path:
    """Return the default project workspace path."""
    return Path(__file__).resolve().parent.parent.parent


def load_review_ledger(workspace_root: str | Path | None = None) -> pl.DataFrame:
    """Load the candidate episode review ledger with standardized review categories."""
    root = Path(workspace_root) if workspace_root else get_default_workspace()
    path = root / "reports" / "phase3" / "episode_review_ledger.csv"
    if not path.exists():
        raise FileNotFoundError(f"Review ledger not found at {path}")
    return pl.read_csv(path)


def load_events_df(workspace_root: str | Path | None = None) -> pl.DataFrame:
    """Load the canonical sensor-reliability events ledger."""
    root = Path(workspace_root) if workspace_root else get_default_workspace()
    path = root / "data" / "processed" / "quality" / "sensor_reliability_events.csv"
    if not path.exists():
        raise FileNotFoundError(f"Sensor events ledger not found at {path}")
    return pl.read_csv(path)


def load_daily_dataset(workspace_root: str | Path | None = None) -> pl.DataFrame:
    """Load daily observations paired with ERA5 meteorological dispersion parameters."""
    root = Path(workspace_root) if workspace_root else get_default_workspace()
    path = root / "reports" / "phase3" / "daily_observations_with_meteorology.csv"
    if not path.exists():
        raise FileNotFoundError(f"Daily meteorological dataset not found at {path}")
    return pl.read_csv(path)


def load_station_weather_audit(workspace_root: str | Path | None = None) -> pl.DataFrame:
    """Load the station weather sensor reliability audit."""
    root = Path(workspace_root) if workspace_root else get_default_workspace()
    path = root / "reports" / "phase3" / "station_weather_reliability_audit.csv"
    if not path.exists():
        return pl.DataFrame()
    return pl.read_csv(path)


def load_episode_observations(
    station_id: str,
    parameter: str,
    start_date: str,
    end_date: str,
    workspace_root: str | Path | None = None,
) -> pl.DataFrame:
    """Fetch 15-minute observations for an episode window with baseline and quality-filtered values."""
    root = Path(workspace_root) if workspace_root else get_default_workspace()
    obs_dir = root / "data" / "processed" / "observations"
    events_path = root / "data" / "processed" / "quality" / "sensor_reliability_events.csv"

    # End date includes the full day (up to 23:59:59)
    start_ts = f"{start_date} 00:00:00+05:30"
    end_ts = f"{end_date} 23:59:59+05:30"

    query = f"""
    WITH raw_obs AS (
        SELECT 
            strftime(timestamp_local, '%Y-%m-%d %H:%M:%S') AS timestamp_local,
            timestamp_local AS ts,
            station_id,
            "{parameter}" AS baseline_value
        FROM read_parquet('{obs_dir.as_posix()}/*/*/*.parquet')
        WHERE station_id = '{station_id}'
          AND timestamp_local >= '{start_ts}'::TIMESTAMPTZ
          AND timestamp_local <= '{end_ts}'::TIMESTAMPTZ
    ),
    events AS (
        SELECT 
            station_id,
            parameter,
            issue_type,
            start_timestamp_local::TIMESTAMPTZ AS start_ts,
            end_timestamp_local::TIMESTAMPTZ AS end_ts
        FROM read_csv_auto('{events_path.as_posix()}')
        WHERE station_id = '{station_id}'
          AND parameter = '{parameter}'
          AND issue_type IN ('saturation_candidate', 'flatline_candidate')
    )
    SELECT 
        r.timestamp_local,
        r.baseline_value,
        CASE 
            WHEN e.issue_type IS NOT NULL THEN NULL
            ELSE r.baseline_value
        END AS filtered_value,
        'VALID' AS qc_flag,
        e.issue_type AS quality_flag
    FROM raw_obs r
    LEFT JOIN events e
        ON r.station_id = e.station_id
       AND r.ts >= e.start_ts
       AND r.ts <= e.end_ts
    ORDER BY r.ts
    """

    con = duckdb.connect()
    try:
        arrow_tbl = con.execute(query).to_arrow_table()
        df = pl.from_arrow(arrow_tbl)
    finally:
        con.close()

    return df


def load_era5_hourly_window(
    start_date: str,
    end_date: str,
    workspace_root: str | Path | None = None,
) -> pl.DataFrame:
    """Fetch hourly ERA5 reanalysis for an episode window."""
    root = Path(workspace_root) if workspace_root else get_default_workspace()
    parquet_path = root / "data" / "processed" / "meteorology" / "mumbai_era5_hourly_2024_2025.parquet"
    if not parquet_path.exists():
        return pl.DataFrame()

    query = f"""
    SELECT 
        timestamp_local,
        era5_boundary_layer_height_m AS boundary_layer_height_m,
        era5_wind_speed_10m_ms AS wind_speed_10m_ms,
        era5_ventilation_coefficient_m2s AS ventilation_coefficient_m2s,
        era5_temperature_2m_c AS temperature_2m_c,
        era5_relative_humidity_2m_pct AS relative_humidity_2m_pct,
        era5_surface_pressure_hpa AS surface_pressure_hpa
    FROM read_parquet('{parquet_path.as_posix()}')
    WHERE date >= '{start_date}'
      AND date <= '{end_date}'
    ORDER BY timestamp_local
    """

    con = duckdb.connect()
    try:
        arrow_tbl = con.execute(query).to_arrow_table()
        df = pl.from_arrow(arrow_tbl)
    finally:
        con.close()

    return df


def calculate_case_robustness_metrics(
    obs_df: pl.DataFrame,
    reference_limit: float,
) -> dict[str, Any]:
    """Calculate baseline vs filtered concentration and completeness shifts for an episode."""
    total_intervals = len(obs_df)
    if total_intervals == 0:
        return {
            "total_intervals": 0,
            "baseline_mean": 0.0,
            "filtered_mean": 0.0,
            "delta_mean": 0.0,
            "flagged_intervals_count": 0,
            "flagged_intervals_pct": 0.0,
            "baseline_exceedance": False,
            "filtered_exceedance": False,
            "interpretation_shift": "No data",
        }

    base_vals = obs_df["baseline_value"].drop_nulls()
    filt_vals = obs_df["filtered_value"].drop_nulls()

    base_mean = round(float(base_vals.mean()), 2) if len(base_vals) > 0 else 0.0
    filt_mean = round(float(filt_vals.mean()), 2) if len(filt_vals) > 0 else 0.0
    delta_mean = round(filt_mean - base_mean, 2)

    flagged_count = int(obs_df.filter(pl.col("quality_flag").is_not_null()).height)
    flagged_pct = round(flagged_count * 100.0 / total_intervals, 2)

    base_exceed = base_mean > reference_limit
    filt_exceed = filt_mean > reference_limit

    if base_exceed and filt_exceed:
        if flagged_count > 0:
            shift_status = f"Elevated finding preserved under quality filtering (concentration shifted by {delta_mean} µg/m³ across {flagged_count} flagged intervals)"
        else:
            shift_status = "No overlapping sensor flags; baseline and quality-filtered results are identical"
    elif base_exceed and not filt_exceed:
        shift_status = (
            "Sensitivity detected: Filtered mean drops below reference level when flagged readings are excluded. "
            "True ambient concentration remains unresolved without independent measurement evidence."
        )
    elif not base_exceed and filt_exceed:
        shift_status = "Increase under filtering; inspect data"
    else:
        shift_status = "Within reference level in both scenarios"

    return {
        "total_intervals": total_intervals,
        "valid_baseline_intervals": len(base_vals),
        "valid_filtered_intervals": len(filt_vals),
        "baseline_mean": base_mean,
        "filtered_mean": filt_mean,
        "delta_mean": delta_mean,
        "flagged_intervals_count": flagged_count,
        "flagged_intervals_pct": flagged_pct,
        "baseline_exceedance": base_exceed,
        "filtered_exceedance": filt_exceed,
        "interpretation_shift": shift_status,
    }
