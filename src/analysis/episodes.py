"""Mumbai AirWatch — High-Pollution Episode Detection and Run-Length Engine.

Screens daily observations against CPCB NAAQS standards and identifies
multi-day acute (>=2 days) and prolonged (>=3 days) pollution episodes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Sequence

import duckdb
import polars as pl

NAAQS_THRESHOLDS = {
    "pm25_ug_m3": 60.0,
    "pm10_ug_m3": 100.0,
    "no2_ug_m3": 80.0,
    "so2_ug_m3": 80.0,
}


@dataclass(frozen=True)
class PollutionEpisode:
    """Represents a consecutive-day pollution exceedance episode."""
    station_id: str
    station_name: str
    parameter: str
    scenario: str
    start_date: str
    end_date: str
    duration_days: int
    peak_value: float
    mean_value: float


def identify_episodes_from_daily_df(
    daily_df: pl.DataFrame,
    parameter: str = "pm25_ug_m3",
    threshold: float | None = None,
    scenario_label: str = "Scenario A",
) -> list[PollutionEpisode]:
    """Identify consecutive exceedance runs from a daily aggregated DataFrame.
    
    A missing/invalid day breaks consecutive runs strictly without artificial bridging.
    """
    if threshold is None:
        threshold = NAAQS_THRESHOLDS.get(parameter, 60.0)

    mean_col = f"{parameter}_mean"
    valid_col = f"{parameter}_is_valid"

    if mean_col not in daily_df.columns:
        return []

    # Sort strictly by station and date
    sorted_df = daily_df.sort(["station_id", "date"])

    episodes: list[PollutionEpisode] = []

    # Process by station
    for st_id in sorted_df["station_id"].unique().to_list():
        st_df = sorted_df.filter(pl.col("station_id") == st_id)
        st_name = st_df["station_name"][0] if "station_name" in st_df.columns else st_id

        current_run: list[tuple[str, float]] = []

        for row in st_df.iter_rows(named=True):
            date_str = str(row["date"])
            is_valid = row.get(valid_col, False)
            val = row.get(mean_col)

            is_exceedance = is_valid and (val is not None) and (val > threshold)

            if is_exceedance:
                if current_run:
                    # Check if consecutive date (previous date + 1 day)
                    prev_date = datetime.strptime(current_run[-1][0], "%Y-%m-%d")
                    curr_date = datetime.strptime(date_str, "%Y-%m-%d")
                    if curr_date == prev_date + timedelta(days=1):
                        current_run.append((date_str, float(val)))
                    else:
                        # Non-consecutive: close out previous episode and start new
                        if len(current_run) >= 1:
                            episodes.append(_build_episode(st_id, st_name, parameter, scenario_label, current_run))
                        current_run = [(date_str, float(val))]
                else:
                    current_run.append((date_str, float(val)))
            else:
                # Exceedance broken
                if len(current_run) >= 1:
                    episodes.append(_build_episode(st_id, st_name, parameter, scenario_label, current_run))
                current_run = []

        # Close out trailing run if any
        if len(current_run) >= 1:
            episodes.append(_build_episode(st_id, st_name, parameter, scenario_label, current_run))

    return episodes


def _build_episode(
    st_id: str,
    st_name: str,
    param: str,
    scenario: str,
    run: list[tuple[str, float]],
) -> PollutionEpisode:
    values = [v for _, v in run]
    return PollutionEpisode(
        station_id=st_id,
        station_name=st_name,
        parameter=param,
        scenario=scenario,
        start_date=run[0][0],
        end_date=run[-1][0],
        duration_days=len(run),
        peak_value=round(max(values), 3),
        mean_value=round(sum(values) / len(values), 3),
    )


def summarize_episodes(
    episodes: list[PollutionEpisode],
) -> pl.DataFrame:
    """Summarize episode counts and duration distributions by station and parameter."""
    if not episodes:
        return pl.DataFrame(schema={
            "station_id": pl.Utf8,
            "station_name": pl.Utf8,
            "parameter": pl.Utf8,
            "scenario": pl.Utf8,
            "total_episodes": pl.Int64,
            "single_day_exceedances": pl.Int64,
            "acute_episodes_2plus_days": pl.Int64,
            "prolonged_episodes_3plus_days": pl.Int64,
            "severe_episodes_5plus_days": pl.Int64,
            "max_duration_days": pl.Int64,
            "total_exceedance_days": pl.Int64,
        })

    rows = []
    for ep in episodes:
        rows.append({
            "station_id": ep.station_id,
            "station_name": ep.station_name,
            "parameter": ep.parameter,
            "scenario": ep.scenario,
            "start_date": ep.start_date,
            "end_date": ep.end_date,
            "duration_days": ep.duration_days,
            "peak_value": ep.peak_value,
            "mean_value": ep.mean_value,
        })

    ep_df = pl.DataFrame(rows)
    
    summary = ep_df.group_by(["station_id", "station_name", "parameter", "scenario"]).agg([
        pl.len().alias("total_episodes"),
        (pl.col("duration_days") == 1).sum().alias("single_day_exceedances"),
        (pl.col("duration_days") >= 2).sum().alias("acute_episodes_2plus_days"),
        (pl.col("duration_days") >= 3).sum().alias("prolonged_episodes_3plus_days"),
        (pl.col("duration_days") >= 5).sum().alias("severe_episodes_5plus_days"),
        pl.col("duration_days").max().alias("max_duration_days"),
        pl.col("duration_days").sum().alias("total_exceedance_days"),
    ])

    return summary.sort(["station_id", "parameter", "scenario"])
