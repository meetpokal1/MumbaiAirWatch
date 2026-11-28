"""Mumbai AirWatch — Quality Sensitivity Analysis Engine.

Quantifies the empirical impact of sensor reliability anomalies (flatlines, saturations)
and physical consistency violations (PM2.5 > PM10) on descriptive metrics and exceedances.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import duckdb
import polars as pl

from src.analysis.aggregation import (
    DEFAULT_DAILY_COMPLETENESS_THRESHOLD,
    aggregate_daily_duckdb,
    aggregate_daily_polars,
)

NAAQS_THRESHOLDS = {
    "pm25_ug_m3": 60.0,
    "pm10_ug_m3": 100.0,
    "no2_ug_m3": 80.0,
    "so2_ug_m3": 80.0,
}


def create_scenario_views(
    con: duckdb.DuckDBPyConnection,
    observations_path: str | Path,
    events_path: str | Path,
) -> None:
    """Create DuckDB views for Scenarios A, B, C, and B+C.
    
    - Scenario A (Baseline): Raw curated observations.
    - Scenario B (Sensor Reliability Filtered): Flatline & saturation candidate intervals set to NULL.
    - Scenario C (Pairwise Consistency Filtered): PM2.5 > PM10 intervals set to NULL.
    - Scenario BC (Combined): Both Scenario B and Scenario C applied.
    """
    obs_str = str(observations_path).replace("\\", "/")
    if not obs_str.endswith("*.parquet") and not obs_str.endswith(".parquet"):
        obs_str = f"{obs_str}/*/*/*.parquet"

    events_str = str(events_path).replace("\\", "/")

    # Create baseline view (Scenario A)
    con.execute(f"CREATE OR REPLACE VIEW scenario_a_obs AS SELECT * FROM read_parquet('{obs_str}')")

    # Load sensor reliability events into table
    con.execute(f"CREATE OR REPLACE TABLE sensor_events AS SELECT * FROM read_csv_auto('{events_str}')")

    # Filter events for sensor failure/unreliability (flatline_candidate, saturation_candidate)
    con.execute("""
        CREATE OR REPLACE VIEW quality_filter_events AS
        SELECT 
            station_id,
            parameter,
            issue_type,
            start_timestamp_local::TIMESTAMPTZ as start_ts,
            end_timestamp_local::TIMESTAMPTZ as end_ts
        FROM sensor_events
        WHERE issue_type IN ('flatline_candidate', 'saturation_candidate')
    """)

    # Scenario B: Exclude sensor events for PM10, PM2.5, NO2, SO2, CO, Ozone, etc.
    # We join or check interval overlap
    con.execute("""
        CREATE OR REPLACE VIEW scenario_b_obs AS
        SELECT 
            o.station_id,
            o.station_name,
            o.timestamp_local,
            o.year,
            CASE 
                WHEN EXISTS (
                    SELECT 1 FROM quality_filter_events e
                    WHERE e.station_id = o.station_id 
                      AND e.parameter = 'pm25_ug_m3'
                      AND o.timestamp_local >= e.start_ts 
                      AND o.timestamp_local <= e.end_ts
                ) THEN NULL 
                ELSE o.pm25_ug_m3 
            END AS pm25_ug_m3,
            CASE 
                WHEN EXISTS (
                    SELECT 1 FROM quality_filter_events e
                    WHERE e.station_id = o.station_id 
                      AND e.parameter = 'pm10_ug_m3'
                      AND o.timestamp_local >= e.start_ts 
                      AND o.timestamp_local <= e.end_ts
                ) THEN NULL 
                ELSE o.pm10_ug_m3 
            END AS pm10_ug_m3,
            CASE 
                WHEN EXISTS (
                    SELECT 1 FROM quality_filter_events e
                    WHERE e.station_id = o.station_id 
                      AND e.parameter = 'no2_ug_m3'
                      AND o.timestamp_local >= e.start_ts 
                      AND o.timestamp_local <= e.end_ts
                ) THEN NULL 
                ELSE o.no2_ug_m3 
            END AS no2_ug_m3,
            CASE 
                WHEN EXISTS (
                    SELECT 1 FROM quality_filter_events e
                    WHERE e.station_id = o.station_id 
                      AND e.parameter = 'so2_ug_m3'
                      AND o.timestamp_local >= e.start_ts 
                      AND o.timestamp_local <= e.end_ts
                ) THEN NULL 
                ELSE o.so2_ug_m3 
            END AS so2_ug_m3,
            CASE 
                WHEN EXISTS (
                    SELECT 1 FROM quality_filter_events e
                    WHERE e.station_id = o.station_id 
                      AND e.parameter = 'co_mg_m3'
                      AND o.timestamp_local >= e.start_ts 
                      AND o.timestamp_local <= e.end_ts
                ) THEN NULL 
                ELSE o.co_mg_m3 
            END AS co_mg_m3,
            CASE 
                WHEN EXISTS (
                    SELECT 1 FROM quality_filter_events e
                    WHERE e.station_id = o.station_id 
                      AND e.parameter = 'ozone_ug_m3'
                      AND o.timestamp_local >= e.start_ts 
                      AND o.timestamp_local <= e.end_ts
                ) THEN NULL 
                ELSE o.ozone_ug_m3 
            END AS ozone_ug_m3,
            o.at_deg_c,
            o.rh_percent,
            o.ws_m_s,
            o.wd_deg,
            o.sr_w_m2,
            o.bp_mm_hg
        FROM scenario_a_obs o
    """)

    # Scenario C: Pairwise physical consistency (mask when pm25 > pm10) applied to Scenario A
    con.execute("""
        CREATE OR REPLACE VIEW scenario_c_obs AS
        SELECT 
            station_id,
            station_name,
            timestamp_local,
            year,
            CASE WHEN pm25_ug_m3 > pm10_ug_m3 THEN NULL ELSE pm25_ug_m3 END AS pm25_ug_m3,
            CASE WHEN pm25_ug_m3 > pm10_ug_m3 THEN NULL ELSE pm10_ug_m3 END AS pm10_ug_m3,
            no2_ug_m3,
            so2_ug_m3,
            co_mg_m3,
            ozone_ug_m3,
            at_deg_c,
            rh_percent,
            ws_m_s,
            wd_deg,
            sr_w_m2,
            bp_mm_hg
        FROM scenario_a_obs
    """)

    # Scenario BC: Combined Scenario B + Scenario C
    con.execute("""
        CREATE OR REPLACE VIEW scenario_bc_obs AS
        SELECT 
            station_id,
            station_name,
            timestamp_local,
            year,
            CASE WHEN pm25_ug_m3 > pm10_ug_m3 THEN NULL ELSE pm25_ug_m3 END AS pm25_ug_m3,
            CASE WHEN pm25_ug_m3 > pm10_ug_m3 THEN NULL ELSE pm10_ug_m3 END AS pm10_ug_m3,
            no2_ug_m3,
            so2_ug_m3,
            co_mg_m3,
            ozone_ug_m3,
            at_deg_c,
            rh_percent,
            ws_m_s,
            wd_deg,
            sr_w_m2,
            bp_mm_hg
        FROM scenario_b_obs
    """)


def filter_polars_scenario_b(
    obs_df: pl.DataFrame,
    events_df: pl.DataFrame,
) -> pl.DataFrame:
    """In-memory filtering for Scenario B on Polars DataFrame."""
    filtered_df = obs_df.clone()
    
    # Filter events for flatline and saturation candidates
    target_events = events_df.filter(
        pl.col("issue_type").is_in(["flatline_candidate", "saturation_candidate"])
    )
    
    if target_events.is_empty():
        return filtered_df

    # Extract timestamps and stations
    for row in target_events.iter_rows(named=True):
        st_id = row["station_id"]
        param = row["parameter"]
        if param not in filtered_df.columns:
            continue
        start_ts = str(row["start_timestamp_local"])
        end_ts = str(row["end_timestamp_local"])
        
        # Mask matching rows to null
        mask = (
            (pl.col("station_id") == st_id) &
            (pl.col("timestamp_local").cast(pl.Utf8) >= start_ts) &
            (pl.col("timestamp_local").cast(pl.Utf8) <= end_ts)
        )
        filtered_df = filtered_df.with_columns(
            pl.when(mask).then(None).otherwise(pl.col(param)).alias(param)
        )
        
    return filtered_df


def filter_polars_scenario_c(obs_df: pl.DataFrame) -> pl.DataFrame:
    """In-memory filtering for Scenario C (PM2.5 > PM10 physical consistency violation)."""
    if "pm25_ug_m3" not in obs_df.columns or "pm10_ug_m3" not in obs_df.columns:
        return obs_df
        
    inversion_mask = pl.col("pm25_ug_m3") > pl.col("pm10_ug_m3")
    return obs_df.with_columns([
        pl.when(inversion_mask).then(None).otherwise(pl.col("pm25_ug_m3")).alias("pm25_ug_m3"),
        pl.when(inversion_mask).then(None).otherwise(pl.col("pm10_ug_m3")).alias("pm10_ug_m3"),
    ])


def compute_scenario_comparison(
    con: duckdb.DuckDBPyConnection,
    parameters: Sequence[str] = ("pm25_ug_m3", "pm10_ug_m3"),
    min_intervals: int = DEFAULT_DAILY_COMPLETENESS_THRESHOLD,
) -> pl.DataFrame:
    """Compute sensitivity comparison across Scenarios A, B, C, and BC.
    
    Returns a Polars DataFrame comparing distribution metrics and exceedance counts.
    """
    scenarios = [
        ("Scenario A (Baseline)", "scenario_a_obs"),
        ("Scenario B (Sensor Reliability Filtered)", "scenario_b_obs"),
        ("Scenario C (Pairwise Filtered)", "scenario_c_obs"),
        ("Scenario B+C (Combined Quality Filtered)", "scenario_bc_obs"),
    ]

    all_summaries = []

    for sc_name, sc_view in scenarios:
        daily_df = aggregate_daily_duckdb(sc_view, con=con, parameters=parameters, min_intervals=min_intervals)
        
        for param in parameters:
            ref_limit = NAAQS_THRESHOLDS.get(param, 60.0)
            mean_col = f"{param}_mean"
            is_valid_col = f"{param}_is_valid"
            
            # Group by station to calculate summary statistics across valid days
            valid_days_df = daily_df.filter(pl.col(is_valid_col))
            
            stats_df = valid_days_df.group_by("station_id").agg([
                pl.col("station_name").first().alias("station_name"),
                pl.len().alias("valid_days"),
                pl.col(mean_col).mean().round(3).alias("mean"),
                pl.col(mean_col).median().round(3).alias("median"),
                pl.col(mean_col).std().round(3).alias("std"),
                pl.col(mean_col).min().round(3).alias("min"),
                pl.col(mean_col).max().round(3).alias("max"),
                pl.col(mean_col).quantile(0.10).round(3).alias("p10"),
                pl.col(mean_col).quantile(0.25).round(3).alias("p25"),
                pl.col(mean_col).quantile(0.75).round(3).alias("p75"),
                pl.col(mean_col).quantile(0.90).round(3).alias("p90"),
                (pl.col(mean_col) > ref_limit).sum().alias("exceedance_days"),
            ]).with_columns([
                (pl.col("p75") - pl.col("p25")).round(3).alias("iqr"),
                (pl.col("exceedance_days") * 100.0 / pl.col("valid_days")).round(2).alias("exceedance_rate_pct"),
                pl.lit(sc_name).alias("scenario"),
                pl.lit(param).alias("parameter"),
                pl.lit(ref_limit).alias("naaqs_reference_limit"),
                (731 - pl.col("valid_days")).alias("excluded_days"),
                (pl.col("valid_days") * 100.0 / 731).round(2).alias("valid_day_pct"),
            ])
            
            all_summaries.append(stats_df)

    combined_df = pl.concat(all_summaries)

    # Calculate deltas relative to Scenario A (Baseline)
    baseline_df = combined_df.filter(pl.col("scenario") == "Scenario A (Baseline)").select([
        "station_id", "parameter",
        pl.col("mean").alias("base_mean"),
        pl.col("median").alias("base_median"),
        pl.col("max").alias("base_max"),
        pl.col("exceedance_days").alias("base_exceedance_days"),
    ])

    final_df = combined_df.join(baseline_df, on=["station_id", "parameter"], how="left").with_columns([
        (pl.col("mean") - pl.col("base_mean")).round(3).alias("delta_mean"),
        (pl.col("median") - pl.col("base_median")).round(3).alias("delta_median"),
        (pl.col("max") - pl.col("base_max")).round(3).alias("delta_max"),
        (pl.col("exceedance_days").cast(pl.Int64) - pl.col("base_exceedance_days").cast(pl.Int64)).alias("delta_exceedance_days"),
    ]).drop(["base_mean", "base_median", "base_max", "base_exceedance_days"])

    return final_df.sort(["station_id", "parameter", "scenario"])
