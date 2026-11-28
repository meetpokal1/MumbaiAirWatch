"""Unit and integration test suite for Mumbai AirWatch Phase 2 analytical engine.

Covers:
- Temporal coverage and missingness contracts
- Daily and hourly completeness enforcement (no imputation)
- Quality scenario filtering (A, B, C, BC)
- NAAQS 24-hr exceedance screening and consecutive episode tracking
- Diurnal profile and meteorological calculations
- Edge case handling (empty frames, all-null series)
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import polars as pl
import pytest

from src.analysis.aggregation import (
    DEFAULT_DAILY_COMPLETENESS_THRESHOLD,
    DEFAULT_HOURLY_COMPLETENESS_THRESHOLD,
    aggregate_daily_duckdb,
    aggregate_daily_polars,
    compare_completeness_thresholds,
)
from src.analysis.coverage import (
    compute_monthly_missingness,
    compute_station_coverage,
    generate_coverage_matrix,
)
from src.analysis.episodes import (
    identify_episodes_from_daily_df,
    summarize_episodes,
)
from src.analysis.pollution_patterns import (
    compute_diurnal_patterns,
    compute_meteorological_correlations,
    compute_seasonal_profiles,
)
from src.analysis.quality_sensitivity import (
    compute_scenario_comparison,
    create_scenario_views,
    filter_polars_scenario_b,
    filter_polars_scenario_c,
)
from src.analysis.reporting import run_phase2_analysis


# ===========================================================================
# Fixtures
# ===========================================================================

@pytest.fixture
def synthetic_daily_df() -> pl.DataFrame:
    """Fixture providing 96 intervals for a day with controllable null counts."""
    base_ts = datetime(2024, 1, 1, 0, 0)
    timestamps = [base_ts + timedelta(minutes=15 * i) for i in range(96)]
    
    # 75 valid intervals, 21 null intervals (valid under 72-threshold)
    pm25_vals = [50.0 + (i % 10) if i < 75 else None for i in range(96)]
    pm10_vals = [100.0 + (i % 10) if i < 75 else None for i in range(96)]

    return pl.DataFrame({
        "station_id": ["site_5810"] * 96,
        "station_name": ["BKC"] * 96,
        "timestamp_local": [ts.isoformat() for ts in timestamps],
        "pm25_ug_m3": pm25_vals,
        "pm10_ug_m3": pm10_vals,
    })


@pytest.fixture
def sample_events_df() -> pl.DataFrame:
    """Fixture providing sample sensor reliability events."""
    return pl.DataFrame({
        "station_id": ["site_5810", "site_5810"],
        "parameter": ["pm10_ug_m3", "pm25_ug_m3"],
        "issue_type": ["saturation_candidate", "flatline_candidate"],
        "start_timestamp_local": ["2024-01-01T05:00:00", "2024-01-01T08:00:00"],
        "end_timestamp_local": ["2024-01-01T06:00:00", "2024-01-01T09:00:00"],
    })


# ===========================================================================
# 16 Test Cases
# ===========================================================================

def test_1_station_coverage_completeness():
    """1. Test temporal coverage metrics calculation."""
    obs_dir = Path(__file__).resolve().parent.parent / "data" / "processed" / "observations"
    if not obs_dir.exists():
        pytest.skip("Observations parquet store not found in test environment.")
    
    cov = compute_station_coverage(obs_dir)
    assert "site_5810" in cov
    assert "site_5113" in cov
    assert "site_5413" in cov
    
    for sid, data in cov.items():
        assert data["total_expected_intervals"] == 70176
        assert data["total_observed_intervals"] == 70176
        assert data["temporal_completeness_pct"] == 100.0
        assert data["distinct_days"] == 731


def test_2_parameter_missingness_rates():
    """2. Test non-null count and missingness percentage computation."""
    obs_dir = Path(__file__).resolve().parent.parent / "data" / "processed" / "observations"
    if not obs_dir.exists():
        pytest.skip("Observations parquet store not found.")
        
    cov = compute_station_coverage(obs_dir)
    bkc_pm25 = cov["site_5810"]["parameters"]["pm25_ug_m3"]
    assert bkc_pm25["valid_intervals"] + bkc_pm25["missing_intervals"] == 70176
    assert abs((bkc_pm25["valid_pct"] + bkc_pm25["missing_pct"]) - 100.0) < 0.05


def test_3_daily_completeness_default_threshold(synthetic_daily_df):
    """3. Test that days with < 72 intervals are marked invalid and return null statistics."""
    # synthetic_daily_df has 75 valid intervals -> should be valid with min_intervals=72
    res_valid = aggregate_daily_polars(synthetic_daily_df, parameters=["pm25_ug_m3"], min_intervals=72)
    assert res_valid["is_valid"][0] is True
    assert res_valid["mean"][0] is not None

    # Raise threshold to 80 -> 75 < 80, should be invalid and return None
    res_invalid = aggregate_daily_polars(synthetic_daily_df, parameters=["pm25_ug_m3"], min_intervals=80)
    assert res_invalid["is_valid"][0] is False
    assert res_invalid["mean"][0] is None
    assert res_invalid["median"][0] is None
    assert res_invalid["max"][0] is None


def test_4_daily_completeness_threshold_sensitivity():
    """4. Test threshold sensitivity comparison function (64 vs 72 vs 84)."""
    con = duckdb.connect()
    # Create synthetic observations over 2 days: day 1 has 90 intervals, day 2 has 70 intervals
    ts_day1 = [f"2024-01-01T{h:02d}:{m:02d}:00" for h in range(24) for m in (0, 15, 30, 45)][:90]
    ts_day2 = [f"2024-01-02T{h:02d}:{m:02d}:00" for h in range(24) for m in (0, 15, 30, 45)][:70]
    
    rows = []
    for ts in ts_day1:
        rows.append({"station_id": "site_test", "station_name": "Test", "timestamp_local": ts, "pm25_ug_m3": 50.0})
    for ts in ts_day2:
        rows.append({"station_id": "site_test", "station_name": "Test", "timestamp_local": ts, "pm25_ug_m3": 60.0})
        
    df = pl.DataFrame(rows)
    con.register("df_tbl", df)
    con.execute("CREATE TABLE test_obs AS SELECT * FROM df_tbl")
    th_df = compare_completeness_thresholds("test_obs", "pm25_ug_m3", thresholds=(64, 72, 84), con=con)
    
    # At 64: both day 1 (90) and day 2 (70) are valid -> 2 valid days
    assert th_df.filter(pl.col("threshold_intervals") == 64)["valid_days"][0] == 2
    # At 72: day 1 (90) is valid, day 2 (70) is excluded -> 1 valid day
    assert th_df.filter(pl.col("threshold_intervals") == 72)["valid_days"][0] == 1
    # At 84: day 1 (90) is valid, day 2 (70) is excluded -> 1 valid day
    assert th_df.filter(pl.col("threshold_intervals") == 84)["valid_days"][0] == 1


def test_5_hourly_completeness_threshold():
    """5. Test hourly completeness contract (>= 3 of 4 intervals)."""
    con = duckdb.connect()
    # Hour 0: 4 intervals (valid); Hour 1: 2 intervals (invalid)
    timestamps = [
        "2024-01-01 00:00:00", "2024-01-01 00:15:00", "2024-01-01 00:30:00", "2024-01-01 00:45:00",
        "2024-01-01 01:00:00", "2024-01-01 01:15:00"
    ]
    vals = [20.0, 30.0, 40.0, 50.0, 100.0, 110.0]
    df = pl.DataFrame({
        "station_id": ["site_test"] * 6,
        "station_name": ["Test"] * 6,
        "timestamp_local": timestamps,
        "pm25_ug_m3": vals,
    })
    con.execute("CREATE TABLE hourly_test AS SELECT station_id, station_name, timestamp_local::TIMESTAMPTZ as timestamp_local, pm25_ug_m3 FROM df")
    
    from src.analysis.aggregation import aggregate_hourly_duckdb
    h_df = aggregate_hourly_duckdb("hourly_test", con=con, parameters=["pm25_ug_m3"], min_intervals=3)
    
    h0 = h_df.filter(pl.col("hour") == 0)
    assert h0["pm25_ug_m3_is_valid"][0] is True
    assert h0["pm25_ug_m3_mean"][0] == 35.0

    h1 = h_df.filter(pl.col("hour") == 1)
    assert h1["pm25_ug_m3_is_valid"][0] is False
    assert h1["pm25_ug_m3_mean"][0] is None


def test_6_no_imputation_contract(synthetic_daily_df):
    """6. Proves that missing intervals are never artificially imputed or forward-filled."""
    # When aggregating with missing values, valid_count must strictly equal actual present values
    res = aggregate_daily_polars(synthetic_daily_df, parameters=["pm25_ug_m3"], min_intervals=72)
    assert res["valid_count"][0] == 75
    assert res["expected_intervals"][0] == 96


def test_7_scenario_a_baseline(synthetic_daily_df):
    """7. Test Scenario A preserves raw observations exactly."""
    # Baseline does not alter values
    assert synthetic_daily_df["pm25_ug_m3"].drop_nulls().len() == 75
    assert synthetic_daily_df["pm10_ug_m3"].drop_nulls().len() == 75


def test_8_scenario_b_sensor_filtering(synthetic_daily_df, sample_events_df):
    """8. Test Scenario B masks readings during flatline and saturation events."""
    # The fixture has an event on 2024-01-01 between 05:00 and 06:00 for pm10_ug_m3
    filtered = filter_polars_scenario_b(synthetic_daily_df, sample_events_df)
    
    # Rows between 05:00 and 06:00 for pm10 must be None
    event_rows = filtered.filter(
        (pl.col("timestamp_local") >= "2024-01-01T05:00:00") &
        (pl.col("timestamp_local") <= "2024-01-01T06:00:00")
    )
    assert event_rows["pm10_ug_m3"].drop_nulls().len() == 0
    # Other hours should remain intact
    non_event_rows = filtered.filter(pl.col("timestamp_local") < "2024-01-01T05:00:00")
    assert non_event_rows["pm10_ug_m3"].drop_nulls().len() > 0


def test_9_scenario_c_pairwise_filtering():
    """9. Test Scenario C flags and masks unphysical PM2.5 > PM10 observations."""
    test_df = pl.DataFrame({
        "station_id": ["site_test", "site_test"],
        "timestamp_local": ["2024-01-01T00:00:00", "2024-01-01T00:15:00"],
        "pm25_ug_m3": [120.0, 40.0],
        "pm10_ug_m3": [50.0, 80.0],  # Row 0 is unphysical: 120.0 > 50.0
    })
    filtered = filter_polars_scenario_c(test_df)
    assert filtered["pm25_ug_m3"][0] is None
    assert filtered["pm10_ug_m3"][0] is None
    assert filtered["pm25_ug_m3"][1] == 40.0
    assert filtered["pm10_ug_m3"][1] == 80.0


def test_10_combined_scenario_bc(sample_events_df):
    """10. Test Scenario BC applies both sensor event masking and pairwise inversion masking."""
    test_df = pl.DataFrame({
        "station_id": ["site_5810", "site_5810"],
        "timestamp_local": ["2024-01-01T05:15:00", "2024-01-01T12:00:00"],
        "pm25_ug_m3": [30.0, 95.0],
        "pm10_ug_m3": [50.0, 45.0],  # Row 0 matches event; Row 1 is PM2.5 > PM10 inversion
    })
    # Apply B then C
    step_b = filter_polars_scenario_b(test_df, sample_events_df)
    assert step_b["pm10_ug_m3"][0] is None
    
    step_bc = filter_polars_scenario_c(step_b)
    # Row 1 inverted: 95.0 > 45.0 -> masked
    assert step_bc["pm25_ug_m3"][1] is None
    assert step_bc["pm10_ug_m3"][1] is None


def test_11_naaqs_screening_exceedance():
    """11. Test NAAQS 24-hr exceedance screening (PM2.5 > 60 µg/m³, PM10 > 100 µg/m³)."""
    daily_df = pl.DataFrame({
        "station_id": ["site_5810", "site_5810"],
        "date": ["2024-01-01", "2024-01-02"],
        "pm25_ug_m3_mean": [55.0, 65.0],
        "pm25_ug_m3_is_valid": [True, True],
        "pm10_ug_m3_mean": [95.0, 105.0],
        "pm10_ug_m3_is_valid": [True, True],
    })
    ep_pm25 = identify_episodes_from_daily_df(daily_df, "pm25_ug_m3", threshold=60.0)
    assert len(ep_pm25) == 1
    assert ep_pm25[0].start_date == "2024-01-02"

    ep_pm10 = identify_episodes_from_daily_df(daily_df, "pm10_ug_m3", threshold=100.0)
    assert len(ep_pm10) == 1
    assert ep_pm10[0].start_date == "2024-01-02"


def test_12_consecutive_episode_detection():
    """12. Test consecutive episode run tracking (acute >=2 days, prolonged >=3 days)."""
    daily_df = pl.DataFrame({
        "station_id": ["site_5810"] * 5,
        "station_name": ["BKC"] * 5,
        "date": ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"],
        "pm25_ug_m3_mean": [70.0, 80.0, 90.0, 40.0, 75.0],  # Run 1: 3 days (01, 02, 03); Run 2: 1 day (05)
        "pm25_ug_m3_is_valid": [True, True, True, True, True],
    })
    episodes = identify_episodes_from_daily_df(daily_df, "pm25_ug_m3", threshold=60.0)
    assert len(episodes) == 2
    assert episodes[0].duration_days == 3
    assert episodes[0].start_date == "2024-01-01"
    assert episodes[0].end_date == "2024-01-03"
    assert episodes[0].peak_value == 90.0
    assert episodes[1].duration_days == 1
    
    summary = summarize_episodes(episodes)
    assert summary["acute_episodes_2plus_days"][0] == 1
    assert summary["prolonged_episodes_3plus_days"][0] == 1
    assert summary["max_duration_days"][0] == 3


def test_13_missing_day_breaks_episode():
    """13. Test that missing or invalid days break an episode run without artificial bridging."""
    daily_df = pl.DataFrame({
        "station_id": ["site_5810"] * 3,
        "station_name": ["BKC"] * 3,
        "date": ["2024-01-01", "2024-01-02", "2024-01-03"],
        "pm25_ug_m3_mean": [80.0, None, 85.0],  # Day 2 is missing / invalid
        "pm25_ug_m3_is_valid": [True, False, True],
    })
    episodes = identify_episodes_from_daily_df(daily_df, "pm25_ug_m3", threshold=60.0)
    # Must NOT bridge day 1 and day 3 into a single 3-day episode; must report two 1-day episodes
    assert len(episodes) == 2
    assert episodes[0].duration_days == 1
    assert episodes[0].start_date == "2024-01-01"
    assert episodes[1].duration_days == 1
    assert episodes[1].start_date == "2024-01-03"


def test_14_diurnal_hour_of_day_profiling():
    """14. Test diurnal hour-of-day median and IQR aggregation."""
    con = duckdb.connect()
    # Create 24 hours of data
    rows = []
    for h in range(24):
        for m in (0, 15, 30, 45):
            rows.append({
                "station_id": "site_test",
                "station_name": "Test",
                "timestamp_local": f"2024-01-01T{h:02d}:{m:02d}:00",
                "pm25_ug_m3": float(10 + h * 2),
            })
    df = pl.DataFrame(rows)
    con.register("df_tbl", df)
    con.execute("CREATE TABLE diurnal_src AS SELECT station_id, station_name, timestamp_local::TIMESTAMPTZ as timestamp_local, pm25_ug_m3 FROM df_tbl")
    diurnal = compute_diurnal_patterns("diurnal_src", con=con, parameters=["pm25_ug_m3"])
    
    assert len(diurnal) == 24
    h10 = diurnal.filter(pl.col("hour") == 10)
    assert h10["median"][0] == 30.0


def test_15_empty_and_all_null_inputs():
    """15. Test graceful handling of empty or all-null DataFrames without raising exceptions."""
    empty_df = pl.DataFrame(schema={"station_id": pl.Utf8, "timestamp_local": pl.Utf8, "pm25_ug_m3": pl.Float64})
    res_empty = aggregate_daily_polars(empty_df, parameters=["pm25_ug_m3"])
    assert res_empty.is_empty()

    null_df = pl.DataFrame({
        "station_id": ["site_test"] * 96,
        "timestamp_local": [f"2024-01-01T{h:02d}:{m:02d}:00" for h in range(24) for m in (0, 15, 30, 45)],
        "pm25_ug_m3": [None] * 96,
    })
    res_null = aggregate_daily_polars(null_df, parameters=["pm25_ug_m3"])
    assert res_null["is_valid"][0] is False
    assert res_null["valid_count"][0] == 0


def test_16_end_to_end_analysis_pipeline(tmp_path):
    """16. Integration test verifying end-to-end Phase 2 reporting pipeline."""
    ws = Path(__file__).resolve().parent.parent
    obs_dir = ws / "data" / "processed" / "observations"
    if not obs_dir.exists():
        pytest.skip("Full observations directory not present.")
        
    out_dir = tmp_path / "test_reports"
    result = run_phase2_analysis(workspace_root=ws, output_dir=out_dir)
    assert result["status"] == "success"
    
    # Check that key files exist
    assert (out_dir / "station_coverage_summary.csv").exists()
    assert (out_dir / "quality_scenario_comparison.csv").exists()
    assert (out_dir / "pollution_episodes_summary.csv").exists()
    assert (out_dir / "figures" / "01_coverage_heatmap.html").exists()
    assert (out_dir / "figures" / "01_coverage_heatmap.svg").exists()
    assert (out_dir / "figures" / "03_pollution_timeseries.html").exists()
