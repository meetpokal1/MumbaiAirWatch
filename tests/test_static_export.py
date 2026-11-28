"""Unit and regression tests for Phase B1 Static Data Export Pipeline.

Verifies:
1. Generation and schema integrity of all exported JSON files in frontend/public/data.
2. Exact numeric parity against canonical episode_review_ledger.csv and decision_workflow_metrics.json.
3. Daily completeness 96-slot binary masks, validity counts, and >=75% quarantine screens.
4. Partitioned episode detail files, 15-minute observations, hourly ERA5 reanalysis windows, and dossiers.
5. Security hygiene: zero leak of credentials, tokens, or absolute host file paths.
6. Payload compression budgets for Cloudflare Workers Static Assets.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import polars as pl
import pytest


@pytest.fixture(scope="module")
def data_dir() -> Path:
    """Path to the frontend/public/data directory."""
    p = Path(__file__).resolve().parent.parent / "frontend" / "public" / "data"
    assert p.is_dir(), f"Export data directory not found at {p}"
    return p


@pytest.fixture(scope="module")
def manifest(data_dir: Path) -> dict[str, Any]:
    with open(data_dir / "manifest.json", "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def kpi_metrics(data_dir: Path) -> dict[str, Any]:
    with open(data_dir / "kpi_metrics.json", "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def episodes_summary(data_dir: Path) -> list[dict[str, Any]]:
    with open(data_dir / "episodes_summary.json", "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def daily_completeness(data_dir: Path) -> dict[str, Any]:
    with open(data_dir / "daily_completeness.json", "r", encoding="utf-8") as f:
        return json.load(f)


# ==============================================================================
# 1. Manifest & Provenance Tests
# ==============================================================================

def test_manifest_schema_and_version(manifest: dict[str, Any]):
    """Verify manifest schema structure, versioning, and required fields."""
    required_keys = [
        "schema_version",
        "export_version",
        "methodology_version",
        "generated_at_utc",
        "project_name",
        "timezone",
        "temporal_scope",
        "analytical_units",
        "screening_reference_thresholds",
        "completeness_screening_protocol",
        "meteorological_dispersion_screens",
        "stations",
        "era5_reanalysis_metadata",
        "data_provenance_and_licensing",
        "scientific_caveats",
    ]
    for k in required_keys:
        assert k in manifest, f"Missing key in manifest: {k}"

    assert manifest["schema_version"] == "1.0.0"
    assert manifest["export_version"] == "1.0.0"
    assert manifest["temporal_scope"]["start_date"] == "2024-01-01"
    assert manifest["temporal_scope"]["end_date"] == "2025-12-31"
    assert manifest["temporal_scope"]["total_calendar_days"] == 731


def test_manifest_verified_era5_coordinates(manifest: dict[str, Any]):
    """Verify ERA5 reanalysis metadata documents requested vs resolved coordinates."""
    era5_meta = manifest["era5_reanalysis_metadata"]
    assert "ERA5" in era5_meta["product_name"]
    assert era5_meta["request_coordinates"]["latitude"] == 19.076
    assert era5_meta["request_coordinates"]["longitude"] == 72.8777
    assert era5_meta["resolved_grid_coordinates"]["latitude"] == 19.086115
    assert era5_meta["resolved_grid_coordinates"]["longitude"] == 72.85291
    assert era5_meta["elevation_m"] == 6.0
    assert "mesoscale" in era5_meta["spatial_caveat"].lower()


def test_manifest_station_metadata(manifest: dict[str, Any]):
    """Verify all 3 monitoring stations are documented with source OpenCity files."""
    stations = manifest["stations"]
    assert len(stations) == 3
    stations_by_id = {s["station_id"]: s for s in stations}
    expected_sids = {"site_5810", "site_5113", "site_5413"}
    assert set(stations_by_id.keys()) == expected_sids

    for sid, meta in stations_by_id.items():
        assert meta["station_id"] == sid
        assert meta["latitude"] > 18.0 and meta["latitude"] < 20.0
        assert meta["longitude"] > 72.0 and meta["longitude"] < 74.0
        assert meta["raw_file_metadata"]["file_size_bytes"] > 10000000


# ==============================================================================
# 2. KPI Metrics & Parity Tests
# ==============================================================================

def test_kpi_metrics_parity_with_canonical_reports(kpi_metrics: dict[str, Any]):
    """Verify exact numeric reconciliation against Phase 3/4/5 canonical ledger."""
    assert kpi_metrics["total_candidate_episodes_assembled"] == 198
    assert kpi_metrics["eligible_candidate_episodes_evaluated"] == 198

    disposition = kpi_metrics["primary_review_disposition_distribution"]
    assert disposition["elevated_both_scenarios"] == 193
    assert disposition["sensitive_to_flagged_measurements"] == 4
    assert disposition["stagnation_screen_not_met"] == 1
    assert disposition["insufficient_evidence_or_coverage"] == 0
    assert sum(disposition.values()) == 198

    flags = kpi_metrics["secondary_evidence_context_flag_distribution"]
    assert flags["regional_low_dispersion_indicators_available"] == 55
    assert flags["regional_stagnation_screen_not_met"] == 1
    assert flags["candidate_overlaps_documented_quality_event"] == 4
    assert flags["screening_outcome_changes_under_sensitivity"] == 1
    assert flags["regional_meteorology_available"] == 137
    assert flags["regional_meteorology_unavailable"] == 61
    assert flags["daily_completeness_screen_passed"] == 198

    quarantine = kpi_metrics["upstream_quarantine_diagnostics"]
    assert quarantine["total_station_days_in_corpus"] == 2193
    assert quarantine["quarantined_station_days"] == 442
    assert quarantine["eligible_station_days"] == 1751
    assert quarantine["total_station_days_in_corpus"] == quarantine["quarantined_station_days"] + quarantine["eligible_station_days"]


# ==============================================================================
# 3. Episodes Summary Table Tests
# ==============================================================================

def test_episodes_summary_count_and_columns(episodes_summary: list[dict[str, Any]]):
    """Verify episodes_summary contains exactly 198 records with required triage columns."""
    assert len(episodes_summary) == 198

    required_fields = [
        "episode_id",
        "station_id",
        "station_name",
        "parameter",
        "pollutant_label",
        "start_date",
        "end_date",
        "duration_days",
        "peak_value",
        "mean_value",
        "reference_limit",
        "primary_review_disposition",
        "dispersion_classification",
        "has_sensor_reliability_event",
        "regional_low_dispersion_flag",
        "regional_stagnation_not_met_flag",
        "candidate_overlaps_quality_event_flag",
        "screening_outcome_changes_flag",
        "meteorological_data_available_flag",
        "meteorological_data_unavailable_flag",
        "daily_completeness_screen_passed",
        "priority_shift_reason",
        "suggested_analyst_action",
    ]

    for item in episodes_summary:
        for f in required_fields:
            assert f in item, f"Missing field {f} in episode {item.get('episode_id')}"
        assert item["duration_days"] >= 1
        assert item["peak_value"] >= item["mean_value"]
        assert item["reference_limit"] in (60.0, 100.0)


def test_episodes_summary_specific_episodes_audit(episodes_summary: list[dict[str, Any]]):
    """Audit known canonical episodes for exact status and flags."""
    by_id = {e["episode_id"]: e for e in episodes_summary}

    # 1. The 1 episode with regional stagnation screen not met
    stag_not_met = by_id["EP-site_5413-pm10-20240707-097"]
    assert stag_not_met["regional_stagnation_not_met_flag"] is True
    assert stag_not_met["primary_review_disposition"] == "Further investigation required (regional stagnation screen not met)"
    assert stag_not_met["dispersion_classification"] == "VENTILATED_ATMOSPHERE"

    # 2. The 1 episode where screening outcome changes under sensitivity
    outcome_changed = by_id["EP-site_5413-pm10-20240603-095"]
    assert outcome_changed["screening_outcome_changes_flag"] is True
    assert outcome_changed["has_sensor_reliability_event"] is True

    # 3. Check the 4 episodes sensitive to flagged measurements
    sensitive_eps = [e for e in episodes_summary if e["primary_review_disposition"] == "Screening result sensitive to flagged measurements"]
    assert len(sensitive_eps) == 4
    for e in sensitive_eps:
        assert e["has_sensor_reliability_event"] is True
        assert e["candidate_overlaps_quality_event_flag"] is True


# ==============================================================================
# 4. Daily Completeness 96-Slot Mask Tests
# ==============================================================================

def test_daily_completeness_structure_and_mask_encoding(daily_completeness: dict[str, Any]):
    """Verify daily completeness structure, 96-slot validity masks, and summary stats."""
    assert daily_completeness["expected_slots_per_day"] == 96
    assert daily_completeness["slot_interval_minutes"] == 15
    assert "96-character binary string" in daily_completeness["mask_encoding"]

    stations = daily_completeness["stations"]
    assert set(stations.keys()) == {"site_5810", "site_5113", "site_5413"}

    total_quarantined_days = 0
    total_screen_passed_days = 0

    for sid, params in stations.items():
        assert "pm25_ug_m3" in params
        assert "pm10_ug_m3" in params
        for param, obj in params.items():
            assert obj["total_days"] == 731
            assert obj["screen_passed_days"] + obj["quarantined_days"] == 731
            total_quarantined_days += obj["quarantined_days"]
            total_screen_passed_days += obj["screen_passed_days"]

            days = obj["days"]
            assert len(days) == 731

            # Validate a sample of days for exact mask properties
            for date_str, stats in list(days.items())[:15]:
                mask = stats["mask"]
                assert len(mask) == 96
                assert set(mask).issubset({"0", "1"})
                assert mask.count("1") == stats["valid"]
                assert stats["pct"] == round(stats["valid"] / 96.0 * 100.0, 2)
                assert stats["passes"] == (stats["valid"] >= 72)

    # Note: total station-days across 3 stations * 731 days = 2,193 station-days
    # Each station-day evaluates PM2.5 and PM10 independently; total quarantined days for PM2.5 + PM10
    assert total_quarantined_days > 0
    assert total_screen_passed_days > 0


# ==============================================================================
# 5. Partitioned Episode Detail Files Tests
# ==============================================================================

def test_partitioned_episode_detail_files_coverage(data_dir: Path, episodes_summary: list[dict[str, Any]]):
    """Verify all 198 episode detail files exist and match summary IDs."""
    ep_dir = data_dir / "episodes"
    assert ep_dir.is_dir()

    exported_files = list(ep_dir.glob("*.json"))
    assert len(exported_files) == 198

    summary_ids = {e["episode_id"] for e in episodes_summary}
    file_ids = {f.stem for f in exported_files}
    assert file_ids == summary_ids


def test_partitioned_episode_detail_content_and_dossier(data_dir: Path):
    """Verify individual episode detail contents, 15-min observations, and precomputed markdown dossiers."""
    ep_dir = data_dir / "episodes"
    sample_file = ep_dir / "EP-site_5113-pm10-20240102-170.json"
    assert sample_file.exists()

    with open(sample_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["schema_version"] == "1.0.0"
    assert data["episode_id"] == "EP-site_5113-pm10-20240102-170"

    # Case metadata
    meta = data["case_metadata"]
    assert meta["station_id"] == "site_5113"
    assert meta["parameter"] == "pm10_ug_m3"
    assert meta["start_date"] == "2024-01-02"

    # Robustness metrics (Scenario A vs B)
    rob = data["robustness_metrics"]
    assert "baseline_mean" in rob
    assert "filtered_mean" in rob
    assert "delta_mean" in rob
    assert "interpretation_shift" in rob

    # 15-minute observations series
    obs = data["observations_15min"]
    assert len(obs) > 0
    first_obs = obs[0]
    assert "t" in first_obs and "base" in first_obs and "filt" in first_obs and "flag" in first_obs

    # Hourly meteorology series
    assert data["has_meteorology"] is True
    met = data["meteorology_hourly"]
    assert len(met) > 0
    first_met = met[0]
    assert "t" in first_met and "blh" in first_met and "ws" in first_met and "vent" in first_met

    # Canonical Markdown dossier
    dossier = data["canonical_dossier_markdown"]
    assert len(dossier) > 200
    assert "EP-site_5113-pm10-20240102-170" in dossier
    assert "Borivali East, Mumbai - MPCB" in dossier
    assert "Quality Sensitivity & Robustness Audit" in dossier
    assert "Regional Meteorological Dispersion Context" in dossier


# ==============================================================================
# 6. Security Hygiene & Path Leakage Tests
# ==============================================================================

def test_security_hygiene_no_path_or_token_leaks(data_dir: Path):
    """Verify no local filesystem paths (C:\\Users...), credentials, or tokens exist in public static JSON."""
    forbidden_substrings = [
        "C:\\Users",
        "c:\\users",
        "/Users/",
        "Bearer ",
        "sk-",
        "password",
        "secret_key",
    ]

    files_to_check = [
        data_dir / "manifest.json",
        data_dir / "kpi_metrics.json",
        data_dir / "episodes_summary.json",
        data_dir / "daily_completeness.json",
    ]
    # Include 10 sample episode detail files
    files_to_check.extend(list((data_dir / "episodes").glob("*.json"))[:10])

    for file_path in files_to_check:
        content = file_path.read_text(encoding="utf-8")
        for forbidden in forbidden_substrings:
            assert forbidden not in content, f"Found leaked pattern '{forbidden}' in {file_path.name}"


# ==============================================================================
# 7. Payload & Compression Budget Tests
# ==============================================================================

def test_payload_sizes_and_gzip_budget(data_dir: Path):
    """Verify exported JSON payloads respect Cloudflare Workers static delivery budgets."""
    manifest_bytes = (data_dir / "manifest.json").stat().st_size
    assert manifest_bytes < 20 * 1024  # <20 KB

    kpi_bytes = (data_dir / "kpi_metrics.json").stat().st_size
    assert kpi_bytes < 10 * 1024  # <10 KB

    summary_bytes = (data_dir / "episodes_summary.json").stat().st_size
    assert summary_bytes < 350 * 1024  # <350 KB raw

    # Check gzipped size of initial page load bundle (manifest + kpi + summary)
    initial_bytes = b"".join([
        (data_dir / "manifest.json").read_bytes(),
        (data_dir / "kpi_metrics.json").read_bytes(),
        (data_dir / "episodes_summary.json").read_bytes(),
    ])
    gzipped_initial = gzip.compress(initial_bytes)
    assert len(gzipped_initial) < 35 * 1024  # <35 KB gzipped initial payload

    # Daily completeness gzipped budget
    dc_bytes = (data_dir / "daily_completeness.json").read_bytes()
    dc_gzipped = gzip.compress(dc_bytes)
    assert len(dc_gzipped) < 80 * 1024  # <80 KB gzipped for entire 2-year 3-station daily mask
