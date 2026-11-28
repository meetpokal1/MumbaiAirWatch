#!/usr/bin/env python3
"""Mumbai AirWatch — Static Data Export Pipeline (Phase B1).

Extracts and exports validated analytical results, episode triage records,
15-minute observation series, regional meteorology, and daily completeness
masks into structured, versioned static JSON assets for the public web app.

Single Source of Truth: Preserves Python/DuckDB analytical outputs and existing
data contracts without re-implementing calculations.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import duckdb
import polars as pl

# Import existing canonical analytical functions and data services
from src.app.data_service import (
    calculate_case_robustness_metrics,
    get_default_workspace,
    load_daily_dataset,
    load_episode_observations,
    load_era5_hourly_window,
    load_events_df,
    load_review_ledger,
    load_station_weather_audit,
)
from src.app.export import generate_markdown_dossier


SCHEMA_VERSION = "1.0.0"
EXPORT_VERSION = "1.0.0"
METHODOLOGY_VERSION = "Phase 5.1 Final Reconciled Protocol"
TIMEZONE = "Asia/Kolkata (IST, UTC+05:30)"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Mumbai AirWatch Static Data Export Pipeline"
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=get_default_workspace(),
        help="Path to Mumbai AirWatch workspace root",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Target output directory (defaults to <workspace>/frontend/public/data)",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Format JSON files with indentation for manual inspection",
    )
    return parser.parse_args()


def export_manifest(workspace_root: Path, out_dir: Path, pretty: bool = False) -> dict[str, Any]:
    """Export manifest.json with data provenance, verified coordinates, and caveats."""
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Load raw acquisition manifest for provenance and SHA256 hashes
    acq_path = workspace_root / "research" / "ACQUISITION_MANIFEST.json"
    acq_hashes = {}
    if acq_path.exists():
        with open(acq_path, "r", encoding="utf-8") as f:
            acq_data = json.load(f)
            for file_entry in acq_data.get("acquired_files", []):
                acq_hashes[file_entry.get("station_id")] = {
                    "filename": file_entry.get("filename"),
                    "sha256": file_entry.get("sha256"),
                    "source_url": file_entry.get("source_url"),
                    "file_size_bytes": file_entry.get("file_size_bytes"),
                }

    # Load ERA5 reanalysis provenance for verified grid coordinates
    era5_path = workspace_root / "data" / "processed" / "meteorology" / "reanalysis_provenance.json"
    era5_meta = {}
    if era5_path.exists():
        with open(era5_path, "r", encoding="utf-8") as f:
            era5_meta = json.load(f)

    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "export_version": EXPORT_VERSION,
        "methodology_version": METHODOLOGY_VERSION,
        "generated_at_utc": now_utc,
        "project_name": "Mumbai AirWatch",
        "project_description": "Ground-Sensor Air Quality Assurance & Meteorological Inversion Analytics",
        "timezone": TIMEZONE,
        "temporal_scope": {
            "start_date": "2024-01-01",
            "end_date": "2025-12-31",
            "total_calendar_days": 731,
            "sampling_interval_minutes": 15,
            "expected_intervals_per_day": 96,
            "total_expected_intervals_per_station": 70176,
            "total_expected_intervals_all_stations": 210528,
        },
        "analytical_units": {
            "pm25_ug_m3": "µg/m³",
            "pm10_ug_m3": "µg/m³",
            "no2_ug_m3": "µg/m³",
            "so2_ug_m3": "µg/m³",
            "co_mg_m3": "mg/m³",
            "ozone_ug_m3": "µg/m³",
            "boundary_layer_height_m": "meters (m)",
            "wind_speed_10m_ms": "meters per second (m/s)",
            "ventilation_coefficient_m2s": "m²/s (BLH * 10m Wind Speed)",
            "temperature_2m_c": "degrees Celsius (°C)",
            "relative_humidity_2m_pct": "percent (%)",
            "surface_pressure_hpa": "hectopascals (hPa)",
        },
        "screening_reference_thresholds": {
            "pm25_ug_m3": 60.0,
            "pm10_ug_m3": 100.0,
            "standard_name": "CPCB 24-hr National Ambient Air Quality Standards (NAAQS)",
            "interpretation_rule": "Daily concentration screening reference; not a formal legal statutory adjudication",
        },
        "completeness_screening_protocol": {
            "rule_name": "Project-defined daily completeness screen",
            "required_intervals_per_day": 72,
            "expected_intervals_per_day": 96,
            "required_completeness_pct": 75.0,
            "quarantined_station_days": 442,
            "quarantine_policy": "Station-days with <72 valid 15-minute readings are excluded from candidate episode assembly to prevent sampling bias",
        },
        "meteorological_dispersion_screens": {
            "stagnation_screen": {
                "max_boundary_layer_height_m": 400.0,
                "max_wind_speed_ms": 2.2,
                "description": "Identifies periods consistent with reduced vertical mixing depth and calm surface winds",
            },
            "ventilated_screen": {
                "min_boundary_layer_height_m": 600.0,
                "min_wind_speed_ms": 3.5,
                "description": "Identifies periods where regional atmospheric conditions exhibited active horizontal and vertical dispersion",
            },
        },
        "stations": [
            {
                "station_id": "site_5810",
                "station_code": "BKC",
                "station_name": "Bandra Kurla Complex, Mumbai - MPCB",
                "agency": "Maharashtra Pollution Control Board (MPCB)",
                "latitude": 19.0657,
                "longitude": 72.8687,
                "elevation_m": 8.0,
                "environment_type": "Commercial / Heavy Traffic Corridor",
                "raw_file_metadata": acq_hashes.get("site_5810", {}),
            },
            {
                "station_id": "site_5113",
                "station_code": "BORIVALI_E",
                "station_name": "Borivali East, Mumbai - MPCB",
                "agency": "Maharashtra Pollution Control Board (MPCB)",
                "latitude": 19.2291,
                "longitude": 72.8598,
                "elevation_m": 22.0,
                "environment_type": "Suburban / Residential / National Park Boundary",
                "raw_file_metadata": acq_hashes.get("site_5113", {}),
            },
            {
                "station_id": "site_5413",
                "station_code": "MULUND_W",
                "station_name": "Mulund West, Mumbai - MPCB",
                "agency": "Maharashtra Pollution Control Board (MPCB)",
                "latitude": 19.1764,
                "longitude": 72.9463,
                "elevation_m": 14.0,
                "environment_type": "Industrial / Mixed Urban",
                "raw_file_metadata": acq_hashes.get("site_5413", {}),
            },
        ],
        "era5_reanalysis_metadata": {
            "product_name": "ECMWF ERA5 Atmospheric Single-Level Reanalysis",
            "provider": "European Centre for Medium-Range Weather Forecasts via Open-Meteo Historical Archive",
            "request_coordinates": era5_meta.get("request_coordinates", {"latitude": 19.076, "longitude": 72.8777}),
            "resolved_grid_coordinates": era5_meta.get("resolved_coordinates", {"latitude": 19.086115, "longitude": 72.85291}),
            "elevation_m": era5_meta.get("elevation_m", 6.0),
            "spatial_resolution": "0.25° x 0.25° (~28 km x 31 km at Mumbai latitude)",
            "total_hourly_records": era5_meta.get("total_hourly_records", 17544),
            "raw_payload_sha256": era5_meta.get("raw_payload_sha256", "19b98b2edb408e413358222cc6af11eac00c7dd5e4fd42687af0d623f38ad80d"),
            "spatial_caveat": (
                "ERA5 is a mesoscale ~31 km reanalysis product representing regional boundary layer and atmospheric "
                "dispersion conditions across the Mumbai metropolitan air basin. It does not resolve localized microclimates, "
                "street-canyon turbulence, or building-downwash wakes. The three monitoring stations are separated by 10.8 to 18.2 km, "
                "which is smaller than the grid cell diagonal (~40 km), and thus share regional mesoscale dispersion context."
            ),
        },
        "data_provenance_and_licensing": {
            "ground_monitoring": {
                "source": "OpenCity India Urban Data Portal (Mumbai Hourly Air Quality Reports)",
                "dataset_id": "a99667bf-a5b8-40ae-9553-1329847292f4",
                "license": "Open Government Data (OGD) / Public Domain",
            },
            "meteorology": {
                "source": "Copernicus Climate Change Service (C3S) ECMWF ERA5",
                "distributor": "Open-Meteo Historical Archive API",
                "license": "Copernicus Open Access / CC-BY 4.0",
            },
        },
        "scientific_caveats": [
            "Reference-level screening: Comparisons evaluate 24-hr concentrations against published CPCB reference levels, not statutory legal non-compliance findings.",
            "Zero-imputation contract: Missing sensor observations are strictly preserved as nulls to prevent interpolation artifacts or false baseline suppression.",
            "Quality sensitivity: Excluding flagged sensor saturation readings reveals statistical sensitivity; true ambient concentration during saturated intervals remains unresolved without independent co-located physical monitoring.",
            "Meteorological screening: The regional stagnation screen does not identify pollution sources or explain why concentrations remained elevated; other atmospheric explanations and measurement issues remain possible.",
        ],
    }

    manifest_file = out_dir / "manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2 if pretty else None, separators=None if pretty else (",", ":"))

    return manifest


def export_kpi_metrics(
    workspace_root: Path, out_dir: Path, ledger_df: pl.DataFrame, pretty: bool = False
) -> dict[str, Any]:
    """Export kpi_metrics.json with reconciled summary counts and distributions."""
    metrics_path = workspace_root / "reports" / "phase3" / "decision_workflow_metrics.json"
    raw_metrics = {}
    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as f:
            raw_metrics = json.load(f)

    # Reconcile directly from ledger_df
    total_candidates = len(ledger_df)
    disp_counts = ledger_df["primary_review_disposition"].value_counts().to_dicts()
    disp_dict = {r["primary_review_disposition"]: r["count"] for r in disp_counts}

    kpi: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "total_candidate_episodes_assembled": total_candidates,
        "eligible_candidate_episodes_evaluated": total_candidates,
        "primary_review_disposition_distribution": {
            "elevated_both_scenarios": disp_dict.get(
                "Reference-level finding remains elevated under both tested scenarios", 0
            ),
            "sensitive_to_flagged_measurements": disp_dict.get(
                "Screening result sensitive to flagged measurements", 0
            ),
            "stagnation_screen_not_met": disp_dict.get(
                "Further investigation required (regional stagnation screen not met)", 0
            ),
            "insufficient_evidence_or_coverage": 0,
        },
        "primary_review_disposition_labels": {
            "elevated_both_scenarios": "Reference-level finding remains elevated under both tested scenarios",
            "sensitive_to_flagged_measurements": "Screening result sensitive to flagged measurements",
            "stagnation_screen_not_met": "Further investigation required (regional stagnation screen not met)",
            "insufficient_evidence_or_coverage": "Insufficient evidence or coverage",
        },
        "secondary_evidence_context_flag_distribution": {
            "regional_low_dispersion_indicators_available": int(
                ledger_df["regional_low_dispersion_flag"].sum()
            ),
            "regional_stagnation_screen_not_met": int(
                ledger_df["regional_stagnation_not_met_flag"].sum()
            ),
            "candidate_overlaps_documented_quality_event": int(
                ledger_df["candidate_overlaps_quality_event_flag"].sum()
            ),
            "screening_outcome_changes_under_sensitivity": int(
                ledger_df["screening_outcome_changes_flag"].sum()
            ),
            "regional_meteorology_available": int(
                ledger_df["meteorological_data_available_flag"].sum()
            ),
            "regional_meteorology_unavailable": int(
                ledger_df["meteorological_data_unavailable_flag"].sum()
            ),
            "daily_completeness_screen_passed": int(
                ledger_df["daily_completeness_screen_passed"].sum()
            ),
        },
        "upstream_quarantine_diagnostics": {
            "total_station_days_in_corpus": 2193,
            "quarantined_station_days": 442,
            "eligible_station_days": 1751,
            "quarantine_reason": (
                "Record had <72 valid 15-minute readings out of 96 expected readings (75% daily completeness screen) "
                "and was excluded during canonical daily aggregation prior to candidate episode assembly."
            ),
        },
        "operational_execution_metrics": {
            "automated_processing_coverage": "100.0% of eligible candidate episodes triaged under reproducible decision rules",
            "cases_flagged_for_specialized_followup": int(
                disp_dict.get("Screening result sensitive to flagged measurements", 0)
                + disp_dict.get("Further investigation required (regional stagnation screen not met)", 0)
            ),
        },
    }

    kpi_file = out_dir / "kpi_metrics.json"
    with open(kpi_file, "w", encoding="utf-8") as f:
        json.dump(kpi, f, indent=2 if pretty else None, separators=None if pretty else (",", ":"))

    return kpi


def export_episodes_summary(
    ledger_df: pl.DataFrame, out_dir: Path, pretty: bool = False
) -> list[dict[str, Any]]:
    """Export episodes_summary.json containing the 198 items for Area A Review Queue."""
    episodes: list[dict[str, Any]] = []

    for row in ledger_df.iter_rows(named=True):
        param = row["parameter"]
        p_label = "PM2.5" if "pm25" in param else "PM10"

        episodes.append({
            "episode_id": row["episode_id"],
            "station_id": row["station_id"],
            "station_name": row["station_name"],
            "parameter": param,
            "pollutant_label": p_label,
            "start_date": row["start_date"],
            "end_date": row["end_date"],
            "duration_days": int(row["duration_days"]),
            "peak_value": float(row["peak_value"]) if row["peak_value"] is not None else None,
            "mean_value": float(row["mean_value"]) if row["mean_value"] is not None else None,
            "reference_limit": float(row["reference_limit"]),
            "primary_review_disposition": row["primary_review_disposition"],
            "dispersion_classification": row["dispersion_classification"],
            "has_sensor_reliability_event": bool(row["has_sensor_reliability_event"]),
            "regional_low_dispersion_flag": bool(row["regional_low_dispersion_flag"]),
            "regional_stagnation_not_met_flag": bool(row["regional_stagnation_not_met_flag"]),
            "candidate_overlaps_quality_event_flag": bool(row["candidate_overlaps_quality_event_flag"]),
            "screening_outcome_changes_flag": bool(row["screening_outcome_changes_flag"]),
            "meteorological_data_available_flag": bool(row["meteorological_data_available_flag"]),
            "meteorological_data_unavailable_flag": bool(row["meteorological_data_unavailable_flag"]),
            "daily_completeness_screen_passed": bool(row["daily_completeness_screen_passed"]),
            "priority_shift_reason": row.get("priority_shift_reason", ""),
            "suggested_analyst_action": row.get("suggested_analyst_action", ""),
        })

    # Sort deterministically by start_date, station_id, parameter
    episodes.sort(key=lambda x: (x["start_date"], x["station_id"], x["parameter"]))

    summary_file = out_dir / "episodes_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(episodes, f, indent=2 if pretty else None, separators=None if pretty else (",", ":"))

    return episodes


def export_daily_completeness(workspace_root: Path, out_dir: Path, pretty: bool = False) -> dict[str, Any]:
    """Export daily_completeness.json with 96-slot validity masks for Area F."""
    obs_pattern = (workspace_root / "data" / "processed" / "observations" / "*" / "*" / "*.parquet").as_posix()

    query = f"""
    SELECT 
        station_id,
        strftime(timestamp_local, '%Y-%m-%d') AS date,
        CAST(date_part('hour', timestamp_local) * 4 + date_part('minute', timestamp_local) / 15 AS INTEGER) AS slot_idx,
        pm25_ug_m3 IS NOT NULL AS pm25_valid,
        pm10_ug_m3 IS NOT NULL AS pm10_valid
    FROM read_parquet('{obs_pattern}')
    ORDER BY station_id, date, slot_idx
    """

    con = duckdb.connect()
    try:
        arrow_table = con.sql(query).to_arrow_table()
        df = pl.from_arrow(arrow_table)
    finally:
        con.close()

    result: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "expected_slots_per_day": 96,
        "slot_interval_minutes": 15,
        "timezone": TIMEZONE,
        "mask_encoding": "96-character binary string ('1' = valid reading, '0' = missing/null reading; slot i is 00:00 + i*15m IST)",
        "stations": {},
    }

    stations = ["site_5810", "site_5113", "site_5413"]
    for sid in stations:
        sid_df = df.filter(pl.col("station_id") == sid)
        result["stations"][sid] = {
            "pm25_ug_m3": {"days": {}, "total_days": 0, "screen_passed_days": 0, "quarantined_days": 0},
            "pm10_ug_m3": {"days": {}, "total_days": 0, "screen_passed_days": 0, "quarantined_days": 0},
        }

        for dt, dt_df in sid_df.group_by("date"):
            dt_str = dt[0] if isinstance(dt, tuple) else dt
            dt_sorted = dt_df.sort("slot_idx")

            p25_mask_chars = ["1" if v else "0" for v in dt_sorted["pm25_valid"].to_list()]
            p10_mask_chars = ["1" if v else "0" for v in dt_sorted["pm10_valid"].to_list()]

            # Pad to 96 if date boundary had dropped records
            if len(p25_mask_chars) < 96:
                p25_mask_chars.extend(["0"] * (96 - len(p25_mask_chars)))
            if len(p10_mask_chars) < 96:
                p10_mask_chars.extend(["0"] * (96 - len(p10_mask_chars)))

            p25_mask = "".join(p25_mask_chars)
            p10_mask = "".join(p10_mask_chars)

            p25_count = p25_mask.count("1")
            p10_count = p10_mask.count("1")

            p25_pass = p25_count >= 72
            p10_pass = p10_count >= 72

            result["stations"][sid]["pm25_ug_m3"]["days"][dt_str] = {
                "valid": p25_count,
                "pct": round(p25_count * 100.0 / 96, 2),
                "passes": p25_pass,
                "mask": p25_mask,
            }
            result["stations"][sid]["pm10_ug_m3"]["days"][dt_str] = {
                "valid": p10_count,
                "pct": round(p10_count * 100.0 / 96, 2),
                "passes": p10_pass,
                "mask": p10_mask,
            }

            result["stations"][sid]["pm25_ug_m3"]["total_days"] += 1
            if p25_pass:
                result["stations"][sid]["pm25_ug_m3"]["screen_passed_days"] += 1
            else:
                result["stations"][sid]["pm25_ug_m3"]["quarantined_days"] += 1

            result["stations"][sid]["pm10_ug_m3"]["total_days"] += 1
            if p10_pass:
                result["stations"][sid]["pm10_ug_m3"]["screen_passed_days"] += 1
            else:
                result["stations"][sid]["pm10_ug_m3"]["quarantined_days"] += 1

    comp_file = out_dir / "daily_completeness.json"
    with open(comp_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2 if pretty else None, separators=None if pretty else (",", ":"))

    return result


def export_episode_details(
    workspace_root: Path,
    out_dir: Path,
    ledger_df: pl.DataFrame,
    events_df: pl.DataFrame,
    pretty: bool = False,
) -> int:
    """Export individual episodes/{episode_id}.json files with observation series and dossier."""
    ep_dir = out_dir / "episodes"
    ep_dir.mkdir(parents=True, exist_ok=True)

    count = 0
    total = len(ledger_df)

    for case in ledger_df.iter_rows(named=True):
        st_id = case["station_id"]
        param = case["parameter"]
        s_dt = case["start_date"]
        e_dt = case["end_date"]
        ref_lim = float(case["reference_limit"])
        ep_id = case["episode_id"]

        # 1. 15-minute observations for this episode window
        obs_df = load_episode_observations(st_id, param, s_dt, e_dt, workspace_root)

        # 2. Robustness metrics (Scenario A vs B)
        rob = calculate_case_robustness_metrics(obs_df, ref_lim)

        # 3. Hourly ERA5 weather window
        era5_df = load_era5_hourly_window(s_dt, e_dt, workspace_root)

        # 4. ERA5 summary stats
        era5_stats = {
            "avg_blh": case.get("avg_blh_m"),
            "min_blh": case.get("min_blh_m"),
            "avg_ws": case.get("avg_ws_ms"),
            "min_ws": round(float(era5_df["wind_speed_10m_ms"].min()), 2)
            if len(era5_df) > 0 and "wind_speed_10m_ms" in era5_df.columns
            else None,
            "avg_vent": case.get("avg_ventilation_m2s"),
            "min_vent": round(float(era5_df["ventilation_coefficient_m2s"].min()), 1)
            if len(era5_df) > 0
            and "ventilation_coefficient_m2s" in era5_df.columns
            and era5_df["ventilation_coefficient_m2s"].drop_nulls().len() > 0
            else None,
            "avg_temp": round(float(era5_df["temperature_2m_c"].mean()), 1)
            if len(era5_df) > 0 and "temperature_2m_c" in era5_df.columns
            else None,
            "min_temp": round(float(era5_df["temperature_2m_c"].min()), 1)
            if len(era5_df) > 0 and "temperature_2m_c" in era5_df.columns
            else None,
            "avg_rh": round(float(era5_df["relative_humidity_2m_pct"].mean()), 1)
            if len(era5_df) > 0 and "relative_humidity_2m_pct" in era5_df.columns
            else None,
            "min_rh": round(float(era5_df["relative_humidity_2m_pct"].min()), 1)
            if len(era5_df) > 0 and "relative_humidity_2m_pct" in era5_df.columns
            else None,
        }

        # 5. Overlapping sensor events
        overlapping_events_df = events_df.filter(
            (pl.col("station_id") == st_id)
            & (pl.col("parameter") == param)
            & (pl.col("issue_type").is_in(["saturation_candidate", "flatline_candidate"]))
            & (pl.col("start_timestamp_local").str.slice(0, 10) <= e_dt)
            & (pl.col("end_timestamp_local").str.slice(0, 10) >= s_dt)
        )
        overlapping_events = overlapping_events_df.to_dicts()

        # 6. Canonical Markdown Dossier generated by authoritative Python engine
        dossier_md = generate_markdown_dossier(case, rob, overlapping_events, era5_stats)

        # 7. Compact 15-minute observations array
        obs_records = []
        for r in obs_df.iter_rows(named=True):
            b_val = r["baseline_value"]
            f_val = r["filtered_value"]
            obs_records.append({
                "t": r["timestamp_local"],
                "base": round(float(b_val), 4) if b_val is not None else None,
                "filt": round(float(f_val), 4) if f_val is not None else None,
                "flag": r["quality_flag"],
            })

        # 8. Compact hourly ERA5 weather series
        era5_records = []
        if len(era5_df) > 0:
            for r in era5_df.iter_rows(named=True):
                era5_records.append({
                    "t": r["timestamp_local"],
                    "blh": round(float(r["boundary_layer_height_m"]), 2)
                    if r["boundary_layer_height_m"] is not None
                    else None,
                    "ws": round(float(r["wind_speed_10m_ms"]), 2)
                    if r["wind_speed_10m_ms"] is not None
                    else None,
                    "vent": round(float(r["ventilation_coefficient_m2s"]), 2)
                    if r["ventilation_coefficient_m2s"] is not None
                    else None,
                    "temp": round(float(r["temperature_2m_c"]), 2)
                    if r["temperature_2m_c"] is not None
                    else None,
                    "rh": round(float(r["relative_humidity_2m_pct"]), 2)
                    if r["relative_humidity_2m_pct"] is not None
                    else None,
                    "pres": round(float(r["surface_pressure_hpa"]), 2)
                    if r["surface_pressure_hpa"] is not None
                    else None,
                })

        detail_payload: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "episode_id": ep_id,
            "case_metadata": case,
            "robustness_metrics": rob,
            "overlapping_events": overlapping_events,
            "era5_summary": era5_stats,
            "has_meteorology": len(era5_records) > 0,
            "observations_15min": obs_records,
            "meteorology_hourly": era5_records,
            "canonical_dossier_markdown": dossier_md,
        }

        detail_path = ep_dir / f"{ep_id}.json"
        with open(detail_path, "w", encoding="utf-8") as f:
            json.dump(
                detail_payload,
                f,
                indent=2 if pretty else None,
                separators=None if pretty else (",", ":"),
            )

        count += 1

    return count


def compute_dir_size_and_gzip(dir_path: Path) -> dict[str, Any]:
    """Calculate raw and compressed sizes for an output directory."""
    total_raw_bytes = 0
    total_gz_bytes = 0
    file_stats = []

    for p in sorted(dir_path.rglob("*.json")):
        raw = p.stat().st_size
        content = p.read_bytes()
        gz = len(gzip.compress(content))
        total_raw_bytes += raw
        total_gz_bytes += gz
        file_stats.append({
            "path": p.relative_to(dir_path).as_posix(),
            "raw_kb": round(raw / 1024, 2),
            "gzip_kb": round(gz / 1024, 2),
        })

    return {
        "file_count": len(file_stats),
        "total_raw_kb": round(total_raw_bytes / 1024, 2),
        "total_gzip_kb": round(total_gz_bytes / 1024, 2),
        "files": file_stats,
    }


def run_static_export(workspace_root: Path | None = None, target_out_dir: Path | None = None, pretty: bool = False) -> dict[str, Any]:
    """Execute the complete Phase B1 static data export pipeline."""
    t_start = time.time()
    root = Path(workspace_root) if workspace_root else get_default_workspace()
    out = Path(target_out_dir) if target_out_dir else root / "frontend" / "public" / "data"

    print("=" * 72)
    print("Mumbai AirWatch — Static Data Export Pipeline (Phase B1)")
    print(f"Workspace: {root}")
    print(f"Output:    {out}")
    print("=" * 72)

    out.mkdir(parents=True, exist_ok=True)

    # 1. Load canonical Phase 3 review ledger and sensor events
    print("\n[1/5] Loading canonical ledger and sensor events...")
    ledger_df = load_review_ledger(root)
    events_df = load_events_df(root)
    print(f"  Loaded {len(ledger_df)} candidate episodes from review ledger.")
    print(f"  Loaded {len(events_df)} sensor reliability events.")

    # 2. Export manifest.json
    print("\n[2/5] Exporting manifest.json (provenance & verified coordinates)...")
    manifest = export_manifest(root, out, pretty=pretty)
    print("  manifest.json written successfully.")

    # 3. Export kpi_metrics.json & episodes_summary.json
    print("\n[3/5] Exporting kpi_metrics.json and episodes_summary.json...")
    kpi = export_kpi_metrics(root, out, ledger_df, pretty=pretty)
    episodes = export_episodes_summary(ledger_df, out, pretty=pretty)
    print(f"  kpi_metrics.json written ({kpi['total_candidate_episodes_assembled']} total candidates).")
    print(f"  episodes_summary.json written ({len(episodes)} triage rows).")

    # 4. Export daily_completeness.json
    print("\n[4/5] Exporting daily_completeness.json (96-slot validity masks for Area F)...")
    completeness = export_daily_completeness(root, out, pretty=pretty)
    print("  daily_completeness.json written across all 3 stations.")

    # 5. Export individual episode detail files
    print("\n[5/5] Exporting 198 partitioned episodes/{episode_id}.json detail files...")
    ep_count = export_episode_details(root, out, ledger_df, events_df, pretty=pretty)
    print(f"  {ep_count} episode detail files written into {out / 'episodes'}.")

    # Measure output file sizes
    size_metrics = compute_dir_size_and_gzip(out)
    duration = time.time() - t_start

    print("\n" + "=" * 72)
    print("Export Summary & Performance Metrics:")
    print(f"  Total JSON files generated: {size_metrics['file_count']}")
    print(f"  Total raw payload size:     {size_metrics['total_raw_kb']} KB ({size_metrics['total_raw_kb']/1024:.2f} MB)")
    print(f"  Total gzipped payload size: {size_metrics['total_gzip_kb']} KB ({size_metrics['total_gzip_kb']/1024:.2f} MB)")
    print(f"  Initial page load payload:  ~{size_metrics['files'][1]['gzip_kb'] + size_metrics['files'][2]['gzip_kb'] + size_metrics['files'][3]['gzip_kb']:.1f} KB gzipped")
    print(f"  Execution time:             {duration:.2f}s")
    print("=" * 72)

    return {
        "status": "SUCCESS",
        "output_directory": str(out),
        "episodes_exported": ep_count,
        "manifest": manifest,
        "kpi": kpi,
        "size_metrics": size_metrics,
        "duration_seconds": round(duration, 2),
    }


if __name__ == "__main__":
    args = parse_args()
    run_static_export(args.workspace, args.out, pretty=args.pretty)
