"""Unit and integration tests for Mumbai AirWatch Phase 3 meteorological context engine.

Covers:
- Station coordinates and reanalysis grid mapping (shared mesoscale cells)
- Schema, units, and non-overwrite guarantee for external reanalysis
- Station-reported weather reliability audit
- Zero row-multiplication contract upon meteorological merge
- Strictly no temperature inversion or causal overclaims without vertical soundings
- Block-bootstrap estimation of meteorological differences
- Decision-support workflow triage (stagnant vs anomalous vs sensor artifact)
- Determinism and graceful error handling
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import polars as pl
import pytest

from src.analysis.episode_context import (
    EpisodeReviewRecord,
    build_episode_review_ledger,
    evaluate_decision_workflows,
)
from src.analysis.meteorology import (
    audit_station_weather_reliability,
    build_daily_meteorological_dataset,
    compare_elevated_vs_reference_periods,
)
from src.analysis.weather_data import (
    STATION_COORDINATES,
    audit_grid_resolution,
    fetch_or_load_era5_reanalysis,
)


@pytest.fixture
def synthetic_daily_met_df() -> pl.DataFrame:
    """Fixture providing paired pollution and meteorological daily data."""
    dates = [f"2024-01-{d:02d}" for d in range(1, 21)]
    # 10 days of high PM with stagnant met, 10 days of low PM with ventilated met
    pm25_vals = [80.0 + (i % 5) if i < 10 else 25.0 + (i % 5) for i in range(20)]
    pm10_vals = [140.0 + (i % 5) if i < 10 else 45.0 + (i % 5) for i in range(20)]
    blh_vals = [220.0 + (i * 5) if i < 10 else 650.0 + (i * 5) for i in range(20)]
    ws_vals = [1.2 if i < 10 else 3.8 for i in range(20)]

    return pl.DataFrame({
        "station_id": ["site_5810"] * 20,
        "station_name": ["BKC"] * 20,
        "date": dates,
        "pm25_ug_m3_mean": pm25_vals,
        "pm25_ug_m3_is_valid": [True] * 20,
        "pm10_ug_m3_mean": pm10_vals,
        "pm10_ug_m3_is_valid": [True] * 20,
        "era5_blh_mean_m": blh_vals,
        "era5_blh_min_m": [b - 50 for b in blh_vals],
        "era5_ws_mean_ms": ws_vals,
        "era5_rh_mean_pct": [65.0] * 20,
        "era5_temp_mean_c": [28.0] * 20,
        "era5_ventilation_mean_m2s": [b * w for b, w in zip(blh_vals, ws_vals)],
        "season": ["Winter"] * 20,
    })


@pytest.fixture
def sample_events_df() -> pl.DataFrame:
    """Fixture providing sensor reliability events."""
    return pl.DataFrame({
        "station_id": ["site_5810", "site_5413"],
        "parameter": ["pm10_ug_m3", "pm10_ug_m3"],
        "issue_type": ["saturation_candidate", "saturation_candidate"],
        "start_timestamp_local": ["2024-01-05T00:00:00", "2024-06-03T19:00:00"],
        "end_timestamp_local": ["2024-01-05T02:00:00", "2024-06-03T20:00:00"],
    })


# ===========================================================================
# Unit & Integration Tests
# ===========================================================================

def test_1_station_coordinates_mapping():
    """1. Test that station coordinates are registered and mapped to 0.25° grid points."""
    assert len(STATION_COORDINATES) == 3
    assert "site_5810" in STATION_COORDINATES
    assert "site_5113" in STATION_COORDINATES
    assert "site_5413" in STATION_COORDINATES
    
    audit = audit_grid_resolution()
    assert "inter_station_distances_km" in audit
    # BKC to Borivali is ~18 km
    assert 15.0 < audit["inter_station_distances_km"]["BKC_to_Borivali_East"] < 25.0


def test_2_shared_grid_cells_detection():
    """2. Explicit test that reanalysis scale (~31km) is recognized as mesoscale."""
    audit = audit_grid_resolution()
    # Inter-station ground distance is less than reanalysis grid diagonal span (~40 km)
    d_max = audit["inter_station_distances_km"]["BKC_to_Borivali_East"]
    assert d_max < 40.0
    assert "shared mesoscale" in audit["grid_resolution_conclusion"]


def test_3_era5_variable_units_and_mapping(tmp_path):
    """3. Test external reanalysis loading, column names, units, and non-overwrite guarantee."""
    reanalysis_file = Path(__file__).resolve().parent.parent / "data" / "processed" / "meteorology" / "mumbai_era5_hourly_2024_2025.parquet"
    if not reanalysis_file.exists():
        pytest.skip("ERA5 reanalysis cache not available in test environment.")

    df = pl.read_parquet(reanalysis_file)
    expected_cols = [
        "timestamp_local", "date", "hour",
        "era5_temperature_2m_c", "era5_relative_humidity_2m_pct",
        "era5_wind_speed_10m_ms", "era5_wind_direction_10m_deg",
        "era5_surface_pressure_hpa", "era5_boundary_layer_height_m",
        "era5_ventilation_coefficient_m2s"
    ]
    for col in expected_cols:
        assert col in df.columns
    # Check that names are era5_ prefixed (non-overwrite guarantee)
    assert not any(c in ["at_deg_c", "rh_percent", "ws_m_s", "bp_mm_hg"] for c in df.columns)


def test_4_station_weather_reliability_audit():
    """4. Test that station-reported weather reliability auditor detects anomalies."""
    obs_dir = Path(__file__).resolve().parent.parent / "data" / "processed" / "observations"
    if not obs_dir.exists():
        pytest.skip("Observations parquet store not found.")

    con = duckdb.connect()
    rel_df = audit_station_weather_reliability(obs_dir, con=con)
    assert len(rel_df) == 3

    borivali = rel_df.filter(pl.col("station_id") == "site_5113")
    # Borivali wind speed is flagged as anomalous
    assert "Anemometer suspect" in borivali["reliability_verdict"][0]
    con.close()


def test_5_no_accidental_row_multiplication(synthetic_daily_met_df, tmp_path):
    """5. Verify zero row multiplication upon joining daily observations with reanalysis."""
    con = duckdb.connect()
    era5_mock = pl.DataFrame({
        "timestamp_local": [f"2024-01-{d:02d}T{h:02d}:00" for d in range(1, 21) for h in range(24)],
        "date": [f"2024-01-{d:02d}" for d in range(1, 21) for _ in range(24)],
        "era5_boundary_layer_height_m": [300.0] * (20 * 24),
        "era5_wind_speed_10m_ms": [2.0] * (20 * 24),
        "era5_temperature_2m_c": [25.0] * (20 * 24),
        "era5_relative_humidity_2m_pct": [60.0] * (20 * 24),
        "era5_surface_pressure_hpa": [1010.0] * (20 * 24),
        "era5_ventilation_coefficient_m2s": [600.0] * (20 * 24),
    })
    mock_parquet = tmp_path / "mock_era5.parquet"
    era5_mock.write_parquet(mock_parquet)

    obs_daily = synthetic_daily_met_df.select([
        "station_id", "station_name", "date", "pm25_ug_m3_mean", "pm25_ug_m3_is_valid"
    ])
    con.register("obs_daily_view", obs_daily)

    merged = build_daily_meteorological_dataset("obs_daily_view", mock_parquet, con=con)
    assert len(merged) == len(obs_daily)  # Exactly 20 rows preserved
    assert "era5_blh_mean_m" in merged.columns
    con.close()


def test_6_handling_missing_weather_values():
    """6. Test graceful comparison when some weather values are missing."""
    df_missing = pl.DataFrame({
        "station_id": ["site_test"] * 10,
        "station_name": ["Test"] * 10,
        "date": [f"2024-01-{d:02d}" for d in range(1, 11)],
        "pm25_ug_m3_mean": [80.0] * 5 + [20.0] * 5,
        "pm25_ug_m3_is_valid": [True] * 10,
        "era5_blh_mean_m": [250.0, None, 240.0, 260.0, None, 600.0, 620.0, None, 650.0, 610.0],
        "era5_ws_mean_ms": [1.5] * 5 + [3.5] * 5,
        "era5_rh_mean_pct": [60.0] * 10,
        "era5_temp_mean_c": [25.0] * 10,
        "era5_ventilation_mean_m2s": [375.0] * 5 + [2100.0] * 5,
        "season": ["Winter"] * 10,
    })
    # Should run without error, using non-null observations
    res = compare_elevated_vs_reference_periods(df_missing, pollutant="pm25_ug_m3", threshold=60.0, min_days_per_group=3)
    assert not res.is_empty()


def test_7_strictly_no_causal_or_inversion_claims(synthetic_daily_met_df):
    """7. Verifies that output descriptions do not use 'inversion' or causal assertions."""
    res = compare_elevated_vs_reference_periods(synthetic_daily_met_df, pollutant="pm25_ug_m3", threshold=60.0, min_days_per_group=5)
    
    # Check text in all string columns
    for row in res.iter_rows(named=True):
        disp_text = row["dispersion_implication"].lower()
        assert "temperature inversion" not in disp_text
        assert "inversion layer" not in disp_text
        assert "caused by" not in disp_text


def test_8_block_bootstrap_temporal_dependence(synthetic_daily_met_df):
    """8. Test block bootstrap produces robust confidence intervals reflecting known differences."""
    res = compare_elevated_vs_reference_periods(
        synthetic_daily_met_df, pollutant="pm25_ug_m3", threshold=60.0, min_days_per_group=5, n_bootstrap=100
    )
    blh_res = res.filter(pl.col("met_variable") == "era5_blh_mean_m")
    assert not blh_res.is_empty()
    delta = blh_res["delta_median"][0]
    ci_low = blh_res["ci_95_lower"][0]
    ci_high = blh_res["ci_95_upper"][0]

    # Stagnant days had BLH ~240m, reference had BLH ~670m -> delta is negative
    assert delta < -300.0
    assert ci_low <= delta <= ci_high


def test_9_episode_review_ledger_assembly(tmp_path, synthetic_daily_met_df, sample_events_df):
    """9. Test assembling episode review records and assigning dual workflow priorities."""
    ep_mock = pl.DataFrame({
        "station_id": ["site_5810", "site_5810"],
        "station_name": ["BKC", "BKC"],
        "parameter": ["pm25_ug_m3", "pm25_ug_m3"],
        "scenario": ["Scenario A (Baseline)", "Scenario A (Baseline)"],
        "start_date": ["2024-01-01", "2024-01-15"],
        "end_date": ["2024-01-04", "2024-01-18"],
        "duration_days": [4, 4],
        "peak_value": [85.0, 75.0],
        "mean_value": [82.0, 72.0],
    })
    ep_path = tmp_path / "episodes.csv"
    ep_mock.write_csv(ep_path)

    ledger = build_episode_review_ledger(ep_path, synthetic_daily_met_df, sample_events_df)
    assert len(ledger) == 2
    assert ledger[0].episode_id.startswith("EP-site_5810")
    assert ledger[0].workflow_1_priority in ["HIGH_PRIORITY_POLLUTION", "MEDIUM_PRIORITY_POLLUTION"]
    assert ledger[0].workflow_2_priority in ["CONCORDANT_STAGNATION_EPISODE", "DISPERSION_SCREEN_NOT_MET", "ANOMALOUS_DISPERSION_SPIKE", "REJECT_SENSOR_ARTIFACT"]


def test_10_reclassification_of_sensor_artifacts(tmp_path, synthetic_daily_met_df, sample_events_df):
    """10. Test that an episode matching a saturation candidate is triaged into REJECT_SENSOR_ARTIFACT."""
    # Episode overlaps 2024-01-05 (which is in sample_events_df for site_5810, pm10)
    ep_mock = pl.DataFrame({
        "station_id": ["site_5810"],
        "station_name": ["BKC"],
        "parameter": ["pm10_ug_m3"],
        "scenario": ["Scenario A (Baseline)"],
        "start_date": ["2024-01-04"],
        "end_date": ["2024-01-06"],
        "duration_days": [3],
        "peak_value": [1000.0],
        "mean_value": [400.0],
    })
    ep_path = tmp_path / "ep_artifact.csv"
    ep_mock.write_csv(ep_path)

    ledger = build_episode_review_ledger(ep_path, synthetic_daily_met_df, sample_events_df)
    assert ledger[0].has_sensor_reliability_event is True
    assert ledger[0].workflow_2_priority == "REJECT_SENSOR_ARTIFACT"
    assert "saturation_candidate" in ledger[0].sensor_event_details


def test_11_anomalous_dispersion_detection(tmp_path, sample_events_df):
    """11. Test that elevated PM when regional conditions do not meet stagnation screen is flagged appropriately."""
    # Met data with very high BLH (800m) and high wind speed (4.5 m/s)
    high_disp_met = pl.DataFrame({
        "station_id": ["site_5810"] * 3,
        "date": ["2024-01-01", "2024-01-02", "2024-01-03"],
        "era5_blh_mean_m": [850.0, 900.0, 820.0],
        "era5_blh_min_m": [600.0, 650.0, 580.0],
        "era5_ws_mean_ms": [4.2, 4.8, 4.0],
        "era5_ventilation_mean_m2s": [3500.0, 4320.0, 3280.0],
    })
    ep_mock = pl.DataFrame({
        "station_id": ["site_5810"],
        "station_name": ["BKC"],
        "parameter": ["pm25_ug_m3"],
        "scenario": ["Scenario A (Baseline)"],
        "start_date": ["2024-01-01"],
        "end_date": ["2024-01-03"],
        "duration_days": [3],
        "peak_value": [120.0],
        "mean_value": [95.0],
    })
    ep_path = tmp_path / "ep_anom.csv"
    ep_mock.write_csv(ep_path)

    ledger = build_episode_review_ledger(ep_path, high_disp_met, sample_events_df)
    assert ledger[0].workflow_2_priority in ["DISPERSION_SCREEN_NOT_MET", "ANOMALOUS_DISPERSION_SPIKE"]
    assert "Further investigation required" in ledger[0].suggested_analyst_action


def test_12_concordant_stagnation_detection(tmp_path, sample_events_df):
    """12. Test that elevated PM during calm shallow BLH is flagged as CONCORDANT_STAGNATION_EPISODE."""
    stag_met = pl.DataFrame({
        "station_id": ["site_5810"] * 3,
        "date": ["2024-01-01", "2024-01-02", "2024-01-03"],
        "era5_blh_mean_m": [220.0, 240.0, 210.0],
        "era5_blh_min_m": [150.0, 160.0, 140.0],
        "era5_ws_mean_ms": [1.1, 1.3, 1.0],
        "era5_ventilation_mean_m2s": [242.0, 312.0, 210.0],
    })
    ep_mock = pl.DataFrame({
        "station_id": ["site_5810"],
        "station_name": ["BKC"],
        "parameter": ["pm25_ug_m3"],
        "scenario": ["Scenario A (Baseline)"],
        "start_date": ["2024-01-01"],
        "end_date": ["2024-01-03"],
        "duration_days": [3],
        "peak_value": [85.0],
        "mean_value": [78.0],
    })
    ep_path = tmp_path / "ep_stag.csv"
    ep_mock.write_csv(ep_path)

    ledger = build_episode_review_ledger(ep_path, stag_met, sample_events_df)
    assert ledger[0].workflow_2_priority == "CONCORDANT_STAGNATION_EPISODE"
    assert ledger[0].dispersion_classification == "STAGNANT_ATMOSPHERE"


def test_13_deterministic_reproducibility(synthetic_daily_met_df):
    """13. Test that repeat runs with fixed seed return bit-identical results."""
    run1 = compare_elevated_vs_reference_periods(
        synthetic_daily_met_df, pollutant="pm25_ug_m3", threshold=60.0, min_days_per_group=5, seed=123
    )
    run2 = compare_elevated_vs_reference_periods(
        synthetic_daily_met_df, pollutant="pm25_ug_m3", threshold=60.0, min_days_per_group=5, seed=123
    )
    assert run1.equals(run2)


def test_14_clear_failure_on_missing_inputs():
    """14. Test clean error or graceful return when input parameters do not exist."""
    empty_df = pl.DataFrame(schema={"station_id": pl.Utf8, "date": pl.Utf8})
    res = compare_elevated_vs_reference_periods(empty_df, pollutant="non_existent")
    assert res.is_empty()
