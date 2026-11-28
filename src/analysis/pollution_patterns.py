"""Mumbai AirWatch — Pollution Patterns and Meteorological Interaction Engine.

Computes diurnal patterns, seasonal regimes, and meteorological correlations
for ground monitoring observations in coastal Mumbai.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import duckdb
import polars as pl

# Mumbai Climatological Season Mapping
SEASONS = {
    "Winter": [12, 1, 2],
    "Summer / Pre-Monsoon": [3, 4, 5],
    "Monsoon": [6, 7, 8, 9],
    "Post-Monsoon": [10, 11],
}

MONTH_TO_SEASON = {
    12: "Winter", 1: "Winter", 2: "Winter",
    3: "Summer / Pre-Monsoon", 4: "Summer / Pre-Monsoon", 5: "Summer / Pre-Monsoon",
    6: "Monsoon", 7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
    10: "Post-Monsoon", 11: "Post-Monsoon",
}


def compute_diurnal_patterns(
    table_or_path: str,
    con: duckdb.DuckDBPyConnection | None = None,
    parameters: Sequence[str] = ("pm25_ug_m3", "pm10_ug_m3", "no2_ug_m3"),
) -> pl.DataFrame:
    """Compute hour-of-day distribution metrics across all stations.
    
    Returns a Polars DataFrame with hour (0-23), median, mean, IQR, p10, p90.
    """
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
    for p in parameters:
        query = f"""
            SELECT 
                station_id,
                arbitrary(station_name) as station_name,
                hour(timestamp_local) as hour,
                count({p}) as valid_count,
                round(avg({p}), 3) as mean,
                round(median({p}), 3) as median,
                round(stddev_samp({p}), 3) as std,
                round(quantile_cont({p}, 0.10), 3) as p10,
                round(quantile_cont({p}, 0.25), 3) as p25,
                round(quantile_cont({p}, 0.75), 3) as p75,
                round(quantile_cont({p}, 0.90), 3) as p90
            FROM {from_clause}
            WHERE {p} IS NOT NULL
            GROUP BY station_id, hour(timestamp_local)
            ORDER BY station_id, hour
        """
        cur = con.cursor()
        df = pl.from_arrow(cur.execute(query).to_arrow_table())
        cur.close()
        df = df.with_columns([
            pl.lit(p).alias("parameter"),
            (pl.col("p75") - pl.col("p25")).round(3).alias("iqr"),
        ])
        rows.append(df)

    if close_con:
        con.close()

    if not rows:
        return pl.DataFrame()

    return pl.concat(rows).sort(["station_id", "parameter", "hour"])


def compute_seasonal_profiles(
    table_or_path: str,
    con: duckdb.DuckDBPyConnection | None = None,
    parameters: Sequence[str] = ("pm25_ug_m3", "pm10_ug_m3", "no2_ug_m3"),
) -> pl.DataFrame:
    """Compute seasonal aggregates (Winter, Summer, Monsoon, Post-Monsoon) by station."""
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
    for p in parameters:
        query = f"""
            WITH seasonal_tagged AS (
                SELECT 
                    station_id,
                    station_name,
                    timestamp_local,
                    {p},
                    CASE 
                        WHEN month(timestamp_local) IN (12, 1, 2) THEN 'Winter'
                        WHEN month(timestamp_local) IN (3, 4, 5) THEN 'Summer / Pre-Monsoon'
                        WHEN month(timestamp_local) IN (6, 7, 8, 9) THEN 'Monsoon'
                        ELSE 'Post-Monsoon'
                    END as season
                FROM {from_clause}
                WHERE {p} IS NOT NULL
            )
            SELECT 
                station_id,
                arbitrary(station_name) as station_name,
                season,
                count(*) as valid_observations,
                round(avg({p}), 3) as mean,
                round(median({p}), 3) as median,
                round(stddev_samp({p}), 3) as std,
                round(quantile_cont({p}, 0.10), 3) as p10,
                round(quantile_cont({p}, 0.25), 3) as p25,
                round(quantile_cont({p}, 0.75), 3) as p75,
                round(quantile_cont({p}, 0.90), 3) as p90,
                round(max({p}), 3) as max
            FROM seasonal_tagged
            GROUP BY station_id, season
            ORDER BY station_id, season
        """
        cur = con.cursor()
        df = pl.from_arrow(cur.execute(query).to_arrow_table())
        cur.close()
        df = df.with_columns([
            pl.lit(p).alias("parameter"),
            (pl.col("p75") - pl.col("p25")).round(3).alias("iqr"),
        ])
        rows.append(df)

    if close_con:
        con.close()

    if not rows:
        return pl.DataFrame()

    return pl.concat(rows).sort(["station_id", "parameter", "season"])


def compute_meteorological_correlations(
    table_or_path: str,
    con: duckdb.DuckDBPyConnection | None = None,
    pollutants: Sequence[str] = ("pm25_ug_m3", "pm10_ug_m3", "no2_ug_m3"),
    met_vars: Sequence[str] = ("at_deg_c", "rh_percent", "ws_m_s", "bp_mm_hg"),
) -> pl.DataFrame:
    """Compute Pearson correlation between pollutants and meteorological variables."""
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

    results = []
    # Get distinct stations
    stations = con.execute(f"SELECT DISTINCT station_id FROM {from_clause}").fetchall()

    for (st_id,) in stations:
        for pol in pollutants:
            for met in met_vars:
                query = f"""
                    SELECT 
                        station_id,
                        arbitrary(station_name) as station_name,
                        count(*) as paired_observations,
                        round(corr({pol}, {met}), 4) as pearson_r
                    FROM {from_clause}
                    WHERE station_id = '{st_id}'
                      AND {pol} IS NOT NULL 
                      AND {met} IS NOT NULL
                    GROUP BY station_id
                """
                res = con.execute(query).fetchone()
                if res and res[2] > 0 and res[3] is not None:
                    results.append({
                        "station_id": res[0],
                        "station_name": res[1],
                        "pollutant": pol,
                        "met_variable": met,
                        "paired_observations": res[2],
                        "pearson_r": res[3],
                    })

    if close_con:
        con.close()

    return pl.DataFrame(results).sort(["station_id", "pollutant", "met_variable"])
