"""Mumbai AirWatch — Temporal Aggregation Engine.

Enforces strict interval-completeness contracts for hourly and daily aggregations.
Prohibits artificial imputation of missing sensor intervals.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

import duckdb
import polars as pl

DEFAULT_DAILY_INTERVALS = 96
DEFAULT_DAILY_COMPLETENESS_THRESHOLD = 72  # 75.0% of 96 intervals
SENSITIVITY_THRESHOLDS = (64, 72, 84)      # ~66.7%, 75.0%, 87.5%

DEFAULT_HOURLY_INTERVALS = 4
DEFAULT_HOURLY_COMPLETENESS_THRESHOLD = 3   # 75.0% of 4 intervals

PRIMARY_POLLUTANTS = ["pm25_ug_m3", "pm10_ug_m3", "no2_ug_m3", "so2_ug_m3", "co_mg_m3", "ozone_ug_m3"]


def aggregate_daily_polars(
    df: pl.DataFrame,
    parameters: Sequence[str] | None = None,
    min_intervals: int = DEFAULT_DAILY_COMPLETENESS_THRESHOLD,
) -> pl.DataFrame:
    """Aggregate a 15-minute Polars DataFrame to daily statistics under completeness rules.
    
    Args:
        df: Polars DataFrame containing 'station_id', 'timestamp_local' (or 'date'), and parameter columns.
        parameters: List of numeric column names to aggregate. Defaults to PRIMARY_POLLUTANTS present in df.
        min_intervals: Minimum valid intervals required for a day to be considered valid.
        
    Returns:
        Polars DataFrame with daily metrics per station, date, and parameter.
    """
    if parameters is None:
        parameters = [p for p in PRIMARY_POLLUTANTS if p in df.columns]

    # Ensure date column exists
    if "date" not in df.columns:
        if "timestamp_local" in df.columns:
            # Extract date string YYYY-MM-DD
            df = df.with_columns(
                pl.col("timestamp_local").cast(pl.Utf8).str.slice(0, 10).alias("date")
            )
        else:
            raise ValueError("Input DataFrame must have 'timestamp_local' or 'date' column.")

    station_col = "station_id" if "station_id" in df.columns else None
    group_cols = [station_col, "date"] if station_col else ["date"]

    results = []
    # Process each parameter independently
    for param in parameters:
        if param not in df.columns:
            continue

        param_df = df.select(group_cols + [param])

        # Group by station and date
        grouped = param_df.group_by(group_cols).agg([
            pl.col(param).drop_nulls().count().alias("valid_count"),
            pl.col(param).drop_nulls().mean().alias("raw_mean"),
            pl.col(param).drop_nulls().median().alias("raw_median"),
            pl.col(param).drop_nulls().std().alias("raw_std"),
            pl.col(param).drop_nulls().min().alias("raw_min"),
            pl.col(param).drop_nulls().max().alias("raw_max"),
            pl.col(param).drop_nulls().quantile(0.10).alias("raw_p10"),
            pl.col(param).drop_nulls().quantile(0.25).alias("raw_p25"),
            pl.col(param).drop_nulls().quantile(0.75).alias("raw_p75"),
            pl.col(param).drop_nulls().quantile(0.90).alias("raw_p90"),
        ])

        # Apply completeness filter strictly: if valid_count < min_intervals, metrics become null
        is_valid_expr = pl.col("valid_count") >= min_intervals
        param_agg = grouped.with_columns([
            pl.lit(param).alias("parameter"),
            pl.lit(DEFAULT_DAILY_INTERVALS).alias("expected_intervals"),
            is_valid_expr.alias("is_valid"),
            (pl.col("valid_count") * 100.0 / DEFAULT_DAILY_INTERVALS).round(2).alias("completeness_pct"),
            pl.when(is_valid_expr).then(pl.col("raw_mean").cast(pl.Float64).round(3)).otherwise(None).alias("mean"),
            pl.when(is_valid_expr).then(pl.col("raw_median").cast(pl.Float64).round(3)).otherwise(None).alias("median"),
            pl.when(is_valid_expr).then(pl.col("raw_std").cast(pl.Float64).round(3)).otherwise(None).alias("std"),
            pl.when(is_valid_expr).then(pl.col("raw_min").cast(pl.Float64).round(3)).otherwise(None).alias("min"),
            pl.when(is_valid_expr).then(pl.col("raw_max").cast(pl.Float64).round(3)).otherwise(None).alias("max"),
            pl.when(is_valid_expr).then(pl.col("raw_p10").cast(pl.Float64).round(3)).otherwise(None).alias("p10"),
            pl.when(is_valid_expr).then(pl.col("raw_p25").cast(pl.Float64).round(3)).otherwise(None).alias("p25"),
            pl.when(is_valid_expr).then(pl.col("raw_p75").cast(pl.Float64).round(3)).otherwise(None).alias("p75"),
            pl.when(is_valid_expr).then(pl.col("raw_p90").cast(pl.Float64).round(3)).otherwise(None).alias("p90"),
        ]).with_columns([
            pl.when(is_valid_expr).then((pl.col("p75") - pl.col("p25")).round(3)).otherwise(None).alias("iqr")
        ]).drop([
            "raw_mean", "raw_median", "raw_std", "raw_min", "raw_max",
            "raw_p10", "raw_p25", "raw_p75", "raw_p90"
        ])

        results.append(param_agg)

    if not results:
        return pl.DataFrame()

    return pl.concat(results).sort(group_cols + ["parameter"])


def aggregate_daily_duckdb(
    table_or_path: str,
    con: duckdb.DuckDBPyConnection | None = None,
    parameters: Sequence[str] | None = None,
    min_intervals: int = DEFAULT_DAILY_COMPLETENESS_THRESHOLD,
) -> pl.DataFrame:
    """Compute daily aggregates from a DuckDB table or Parquet path using optimized SQL.
    
    Returns a wide daily table per station and date with mean, count, and validity flags.
    """
    close_con = False
    if con is None:
        con = duckdb.connect()
        close_con = True

    if parameters is None:
        parameters = PRIMARY_POLLUTANTS

    src = table_or_path
    if "/" in src or "\\" in src or src.endswith(".parquet"):
        src_path = str(src).replace("\\", "/")
        if not src_path.endswith("*.parquet") and not src_path.endswith(".parquet"):
            src_path = f"{src_path}/*/*/*.parquet"
        from_clause = f"read_parquet('{src_path}')"
    else:
        from_clause = src

    agg_exprs = []
    for p in parameters:
        agg_exprs.extend([
            f"count({p}) AS {p}_valid_count",
            f"round(count({p}) * 100.0 / {DEFAULT_DAILY_INTERVALS}, 2) AS {p}_completeness_pct",
            f"(count({p}) >= {min_intervals}) AS {p}_is_valid",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(avg({p}), 3) ELSE NULL END AS {p}_mean",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(median({p}), 3) ELSE NULL END AS {p}_median",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(min({p}), 3) ELSE NULL END AS {p}_min",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(max({p}), 3) ELSE NULL END AS {p}_max",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(stddev_samp({p}), 3) ELSE NULL END AS {p}_std",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(quantile_cont({p}, 0.10), 3) ELSE NULL END AS {p}_p10",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(quantile_cont({p}, 0.25), 3) ELSE NULL END AS {p}_p25",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(quantile_cont({p}, 0.75), 3) ELSE NULL END AS {p}_p75",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(quantile_cont({p}, 0.90), 3) ELSE NULL END AS {p}_p90",
        ])

    query = f"""
        SELECT 
            station_id,
            arbitrary(station_name) as station_name,
            strftime(timestamp_local::TIMESTAMPTZ, '%Y-%m-%d') as date,
            {', '.join(agg_exprs)}
        FROM {from_clause}
        GROUP BY station_id, strftime(timestamp_local::TIMESTAMPTZ, '%Y-%m-%d')
        ORDER BY station_id, date
    """
    cur = con.cursor()
    df = pl.from_arrow(cur.execute(query).to_arrow_table())
    cur.close()

    if close_con:
        con.close()

    return df


def aggregate_hourly_duckdb(
    table_or_path: str,
    con: duckdb.DuckDBPyConnection | None = None,
    parameters: Sequence[str] | None = None,
    min_intervals: int = DEFAULT_HOURLY_COMPLETENESS_THRESHOLD,
) -> pl.DataFrame:
    """Compute hourly aggregates from DuckDB under completeness rules (default >= 3 of 4)."""
    close_con = False
    if con is None:
        con = duckdb.connect()
        close_con = True

    if parameters is None:
        parameters = PRIMARY_POLLUTANTS

    src = table_or_path
    if "/" in src or "\\" in src or src.endswith(".parquet"):
        src_path = str(src).replace("\\", "/")
        if not src_path.endswith("*.parquet") and not src_path.endswith(".parquet"):
            src_path = f"{src_path}/*/*/*.parquet"
        from_clause = f"read_parquet('{src_path}')"
    else:
        from_clause = src

    agg_exprs = []
    for p in parameters:
        agg_exprs.extend([
            f"count({p}) AS {p}_valid_count",
            f"(count({p}) >= {min_intervals}) AS {p}_is_valid",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(avg({p}), 3) ELSE NULL END AS {p}_mean",
            f"CASE WHEN count({p}) >= {min_intervals} THEN round(median({p}), 3) ELSE NULL END AS {p}_median",
        ])

    query = f"""
        SELECT 
            station_id,
            arbitrary(station_name) as station_name,
            strftime(timestamp_local::TIMESTAMPTZ, '%Y-%m-%d') as date,
            hour(timestamp_local::TIMESTAMPTZ) as hour,
            {', '.join(agg_exprs)}
        FROM {from_clause}
        GROUP BY station_id, strftime(timestamp_local::TIMESTAMPTZ, '%Y-%m-%d'), hour(timestamp_local::TIMESTAMPTZ)
        ORDER BY station_id, date, hour
    """
    cur = con.cursor()
    df = pl.from_arrow(cur.execute(query).to_arrow_table())
    cur.close()

    if close_con:
        con.close()

    return df


def compare_completeness_thresholds(
    table_or_path: str,
    parameter: str = "pm25_ug_m3",
    thresholds: Sequence[int] = SENSITIVITY_THRESHOLDS,
    con: duckdb.DuckDBPyConnection | None = None,
) -> pl.DataFrame:
    """Compare the impact of different completeness thresholds (e.g., 64, 72, 84) on valid days and mean."""
    close_con = False
    if con is None:
        con = duckdb.connect()
        close_con = True

    src = table_or_path
    if "/" in src or "\\" in src or src.endswith(".parquet"):
        src_path = str(src).replace("\\", "/")
        if not src_path.endswith("*.parquet") and not src_path.endswith(".parquet"):
            src_path = f"{src_path}/*/*/*.parquet"
        from_clause = f"read_parquet('{src_path}')"
    else:
        from_clause = src

    rows = []
    for th in thresholds:
        th_pct = round(th * 100.0 / DEFAULT_DAILY_INTERVALS, 1)
        query = f"""
            WITH daily_counts AS (
                SELECT 
                    station_id,
                    arbitrary(station_name) as station_name,
                    strftime(timestamp_local::TIMESTAMPTZ, '%Y-%m-%d') as date,
                    count({parameter}) as valid_intervals,
                    avg({parameter}) as day_mean
                FROM {from_clause}
                GROUP BY station_id, strftime(timestamp_local::TIMESTAMPTZ, '%Y-%m-%d')
            )
            SELECT 
                station_id,
                arbitrary(station_name) as station_name,
                count(*) as total_days,
                count(CASE WHEN valid_intervals >= {th} THEN 1 END) as valid_days,
                count(CASE WHEN valid_intervals < {th} THEN 1 END) as excluded_days,
                round(count(CASE WHEN valid_intervals >= {th} THEN 1 END) * 100.0 / count(*), 2) as valid_day_pct,
                round(avg(CASE WHEN valid_intervals >= {th} THEN day_mean END), 3) as mean_across_valid_days,
                round(median(CASE WHEN valid_intervals >= {th} THEN day_mean END), 3) as median_across_valid_days
            FROM daily_counts
            GROUP BY station_id
            ORDER BY station_id
        """
        cur = con.cursor()
        th_df = pl.from_arrow(cur.execute(query).to_arrow_table())
        cur.close()
        th_df = th_df.with_columns([
            pl.lit(parameter).alias("parameter"),
            pl.lit(th).alias("threshold_intervals"),
            pl.lit(th_pct).alias("threshold_pct"),
        ])
        rows.append(th_df)

    if close_con:
        con.close()

    return pl.concat(rows).sort(["station_id", "threshold_intervals"])
