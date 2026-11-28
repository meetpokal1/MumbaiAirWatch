"""Unit and integration tests for Mumbai AirWatch canonical loader."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb
import pytest

from src.ingestion.loader import (
    AirWatchLoader,
    LoaderConfig,
    ChecksumMismatchError,
    MalformedRowError,
    TimestampContractError,
    RAW_HEADER_MAPPING,
    CURATED_OBSERVATION_COLUMNS,
    DEAD_CHANNELS,
    LOCAL_TZ,
)

SAMPLE_HEADER = list(RAW_HEADER_MAPPING.keys())

def make_sample_row(
    station_id="site_5810",
    state="Maharashtra",
    city="Mumbai",
    station_name="BKC",
    timestamp="2024-01-01T00:00:00.000000+0000",
    pm25="50.0",
    pm10="100.0",
    **kwargs
) -> list:
    """Helper to create a 29-element row matching SAMPLE_HEADER."""
    row_dict = {
        "Station ID": station_id,
        "State": state,
        "City": city,
        "Station Name": station_name,
        "Timestamp": timestamp,
        "PM2.5 (\u00b5g/m\u00b3)": pm25,
        "PM10 (\u00b5g/m\u00b3)": pm10,
        "NO (\u00b5g/m\u00b3)": "10.0",
        "NO2 (\u00b5g/m\u00b3)": "20.0",
        "NOx (ppb)": "30.0",
        "NH3 (\u00b5g/m\u00b3)": "5.0",
        "SO2 (\u00b5g/m\u00b3)": "2.0",
        "CO (mg/m\u00b3)": "0.5",
        "Ozone (\u00b5g/m\u00b3)": "15.0",
        "Benzene (\u00b5g/m\u00b3)": "1.0",
        "Toluene (\u00b5g/m\u00b3)": "",
        "Xylene (\u00b5g/m\u00b3)": "",
        "O Xylene (\u00b5g/m\u00b3)": "",
        "Eth-Benzene (\u00b5g/m\u00b3)": "",
        "MP-Xylene (\u00b5g/m\u00b3)": "",
        "AT (\u00b0C)": "28.0",
        "RH (%)": "65.0",
        "WS (m/s)": "1.5",
        "WD (deg)": "180.0",
        "RF (mm)": "0.0",
        "TOT-RF (mm)": "0.0",
        "SR (W/mt2)": "100.0",
        "BP (mmHg)": "",
        "VWS (m/s)": "",
    }
    row_dict.update(kwargs)
    return [row_dict[h] for h in SAMPLE_HEADER]


def write_test_csv(file_path: Path, rows: list) -> None:
    """Write synthetic CSV file with SAMPLE_HEADER."""
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(SAMPLE_HEADER)
        for r in rows:
            writer.writerow(r)


# ---------------------------------------------------------------------------
# Test Cases 1 through 16
# ---------------------------------------------------------------------------

def test_01_sha256_mismatch_detected(tmp_path):
    """Test 1: SHA-256 mismatch against manifest triggers ChecksumMismatchError."""
    csv_file = tmp_path / "test_station.csv"
    write_test_csv(csv_file, [make_sample_row()])

    loader = AirWatchLoader(LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out"))
    wrong_hash = "0" * 64

    with pytest.raises(ChecksumMismatchError) as exc_info:
        loader.validate_source_checksum(csv_file, expected_sha256=wrong_hash)
    assert "Cryptographic checksum mismatch" in str(exc_info.value)


def test_02_exact_boundary_token_skipped_and_logged(tmp_path):
    """Test 2: The exact '2025' boundary token between years is skipped and logged."""
    csv_file = tmp_path / "test_station.csv"
    r1 = make_sample_row(timestamp="2024-12-31T23:30:00.000000+0000")
    r2 = make_sample_row(timestamp="2024-12-31T23:45:00.000000+0000")
    boundary = ["2025"]  # 1-element row
    r3 = make_sample_row(timestamp="2025-01-01T00:00:00.000000+0000")
    r4 = make_sample_row(timestamp="2025-01-01T00:15:00.000000+0000")

    write_test_csv(csv_file, [r1, r2, boundary, r3, r4])

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=10)
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    assert len(obs) == 4
    assert summary.boundary_tokens_quarantined == 1
    boundary_events = [e for e in loader.events if e.parameter == "stream_concatenation_boundary"]
    assert len(boundary_events) == 1
    assert boundary_events[0].repeated_or_measured_value == "2025"


def test_03_unrelated_malformed_row_rejected(tmp_path):
    """Test 3: An unrelated corrupted row (wrong column count) raises MalformedRowError."""
    csv_file = tmp_path / "test_corrupted.csv"
    r1 = make_sample_row(timestamp="2024-01-01T00:00:00.000000+0000")
    corrupt = ["corrupt", "data", "only_3_fields"]
    r2 = make_sample_row(timestamp="2024-01-01T00:15:00.000000+0000")

    write_test_csv(csv_file, [r1, corrupt, r2])

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out")
    loader = AirWatchLoader(config)

    with pytest.raises(MalformedRowError) as exc_info:
        loader.stream_and_audit_file(csv_file)
    assert "expected 29 columns, got 3" in str(exc_info.value)


def test_04_header_normalization_and_alias_mapping():
    """Test 4: Raw header tokens normalize cleanly to canonical snake_case."""
    loader = AirWatchLoader(LoaderConfig(input_dir=Path("."), output_dir=Path(".")))
    can_headers, col_map = loader.map_headers(SAMPLE_HEADER)

    assert len(can_headers) == 29
    assert col_map[0] == "station_id"
    assert col_map[4] == "timestamp_source_raw"
    assert col_map[5] == "pm25_ug_m3"
    assert col_map[6] == "pm10_ug_m3"
    assert col_map[20] == "at_deg_c"
    assert col_map[26] == "sr_w_m2"


def test_05_numeric_and_null_parsing(tmp_path):
    """Test 5: Valid floats parse, empty/NA strings become null, invalid text is audited."""
    csv_file = tmp_path / "test_numeric.csv"
    r1 = make_sample_row(pm25="", pm10="123.45")
    r2 = make_sample_row(timestamp="2024-01-01T00:15:00.000000+0000", pm25="INVALID_FLOAT", pm10="NA")
    write_test_csv(csv_file, [r1, r2])

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=10)
    loader = AirWatchLoader(config)
    obs, _ = loader.stream_and_audit_file(csv_file)

    assert obs[0]["pm25_ug_m3"] is None
    assert obs[0]["pm10_ug_m3"] == 123.45
    assert obs[1]["pm25_ug_m3"] is None
    assert obs[1]["pm10_ug_m3"] is None

    parse_events = [e for e in loader.events if e.issue_type == "numeric_parse_failure"]
    assert len(parse_events) == 1
    assert parse_events[0].repeated_or_measured_value == "INVALID_FLOAT"


def test_06_timezone_preserves_wall_clock_hour():
    """Test 6: Timezone parser attaches Asia/Kolkata without shifting wall-clock hour."""
    raw = "2024-01-01T00:00:00.000000+0000"
    dt_local, iso_local, year = AirWatchLoader.parse_wallclock_ist(raw)

    assert dt_local.hour == 0
    assert dt_local.minute == 0
    assert dt_local.second == 0
    assert iso_local == "2024-01-01T00:00:00+05:30"
    assert year == 2024

    # Corresponding UTC instant is 5h 30m earlier (previous day 18:30)
    utc_dt = dt_local.astimezone(timezone.utc)
    assert utc_dt.year == 2023
    assert utc_dt.month == 12
    assert utc_dt.day == 31
    assert utc_dt.hour == 18
    assert utc_dt.minute == 30


def test_07_fifteen_minute_interval_retained():
    """Test 7: A 15-minute interval remains exactly 900 seconds after timezone localization."""
    t1 = "2024-01-01T00:00:00.000000+0000"
    t2 = "2024-01-01T00:15:00.000000+0000"

    dt1, _, _ = AirWatchLoader.parse_wallclock_ist(t1)
    dt2, _, _ = AirWatchLoader.parse_wallclock_ist(t2)

    diff_seconds = (dt2 - dt1).total_seconds()
    assert diff_seconds == 900.0


def test_08_duplicate_timestamps_detected(tmp_path):
    """Test 8: Duplicate observation timestamps are detected and flagged in audit."""
    csv_file = tmp_path / "test_dup.csv"
    r1 = make_sample_row(timestamp="2024-01-01T00:00:00.000000+0000")
    r2 = make_sample_row(timestamp="2024-01-01T00:00:00.000000+0000")  # duplicate
    write_test_csv(csv_file, [r1, r2])

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=10)
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    assert summary.duplicate_timestamps_count == 1
    dup_events = [e for e in loader.events if e.issue_type == "duplicate_timestamp"]
    assert len(dup_events) == 1


def test_09_missing_timestamp_interval_detected(tmp_path):
    """Test 9: Gaps in the 15-minute cadence are flagged as cadence_gap audit events."""
    csv_file = tmp_path / "test_gap.csv"
    r1 = make_sample_row(timestamp="2024-01-01T00:00:00.000000+0000")
    r2 = make_sample_row(timestamp="2024-01-01T01:00:00.000000+0000")  # 45 min gap
    write_test_csv(csv_file, [r1, r2])

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=10)
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    assert summary.missing_cadence_intervals_count == 3
    gap_events = [e for e in loader.events if e.issue_type == "cadence_gap"]
    assert len(gap_events) == 1
    assert gap_events[0].repeated_or_measured_value == "3600.0"


def test_10_long_repeated_value_run_triggers_flatline(tmp_path):
    """Test 10: Long repeated value run at or above threshold triggers flatline_candidate."""
    csv_file = tmp_path / "test_flatline.csv"
    threshold = 5
    rows = []
    for i in range(7):
        m = i * 15
        h = m // 60
        mn = m % 60
        ts = f"2024-01-01T{h:02d}:{mn:02d}:00.000000+0000"
        rows.append(make_sample_row(timestamp=ts, pm10="50.12"))
    # Followed by a changed value
    rows.append(make_sample_row(timestamp="2024-01-01T01:45:00.000000+0000", pm10="80.0"))

    write_test_csv(csv_file, rows)

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=threshold)
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    flatline_events = [e for e in loader.events if e.issue_type == "flatline_candidate" and e.parameter == "pm10_ug_m3"]
    assert len(flatline_events) == 1
    assert flatline_events[0].run_length_intervals == 7
    assert flatline_events[0].repeated_or_measured_value == "50.12"


def test_11_short_repeated_value_run_does_not_trigger_flatline(tmp_path):
    """Test 11: A run below the flatline threshold does not trigger flatline_candidate."""
    csv_file = tmp_path / "test_short_run.csv"
    threshold = 10
    rows = []
    for i in range(4):
        m = i * 15
        ts = f"2024-01-01T00:{m:02d}:00.000000+0000"
        rows.append(make_sample_row(timestamp=ts, pm10="50.12"))
    rows.append(make_sample_row(timestamp="2024-01-01T01:00:00.000000+0000", pm10="90.0"))

    write_test_csv(csv_file, rows)

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=threshold)
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    flatline_events = [e for e in loader.events if e.issue_type == "flatline_candidate" and e.parameter == "pm10_ug_m3"]
    assert len(flatline_events) == 0


def test_12_saturation_candidate_flagged_without_modifying_value(tmp_path):
    """Test 12: Saturation ceilings are flagged in audit while preserving measured values."""
    csv_file = tmp_path / "test_sat.csv"
    r1 = make_sample_row(station_id="site_5113", pm10="985.0")
    write_test_csv(csv_file, [r1])

    config = LoaderConfig(
        input_dir=tmp_path,
        output_dir=tmp_path / "out",
        saturation_rules={"site_5113": {"pm10_ug_m3": 985.0}},
        flatline_threshold_intervals=10,
    )
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    assert obs[0]["pm10_ug_m3"] == 985.0  # Kept intact!
    sat_events = [e for e in loader.events if e.issue_type == "saturation_candidate"]
    assert len(sat_events) == 1
    assert sat_events[0].repeated_or_measured_value == "985.0"


def test_13_pm25_gt_pm10_flagged_with_correct_diff(tmp_path):
    """Test 13: Physical inversion PM2.5 > PM10 is flagged with the exact delta."""
    csv_file = tmp_path / "test_inversion.csv"
    r1 = make_sample_row(pm25="150.0", pm10="100.0")  # PM2.5 > PM10 by 50.0
    write_test_csv(csv_file, [r1])

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=10)
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    assert summary.pm25_gt_pm10_count == 1
    inv_events = [e for e in loader.events if e.issue_type == "physical_consistency_violation"]
    assert len(inv_events) == 1
    assert "+50.0" in inv_events[0].details
    assert obs[0]["pm25_ug_m3"] == 150.0
    assert obs[0]["pm10_ug_m3"] == 100.0


def test_14_entirely_empty_columns_logged_as_dead_channels(tmp_path):
    """Test 14: Confirmed 100% empty channels are logged as dead_channel."""
    csv_file = tmp_path / "test_dead.csv"
    r1 = make_sample_row(timestamp="2024-01-01T00:00:00.000000+0000")
    r2 = make_sample_row(timestamp="2024-01-01T00:15:00.000000+0000")
    write_test_csv(csv_file, [r1, r2])

    config = LoaderConfig(input_dir=tmp_path, output_dir=tmp_path / "out", flatline_threshold_intervals=10)
    loader = AirWatchLoader(config)
    obs, summary = loader.stream_and_audit_file(csv_file)

    dead_events = [e for e in loader.events if e.issue_type == "dead_channel"]
    dead_params = {e.parameter for e in dead_events}
    assert DEAD_CHANNELS.issubset(dead_params)


def test_15_partitioned_parquet_outputs_readable_and_match_row_count(tmp_path):
    """Test 15: Curated Parquet files can be queried via DuckDB and match row count."""
    csv_file = tmp_path / "in" / "test_station.csv"
    csv_file.parent.mkdir(parents=True)
    out_dir = tmp_path / "processed"

    r1 = make_sample_row(timestamp="2024-01-01T00:00:00.000000+0000")
    r2 = make_sample_row(timestamp="2024-01-01T00:15:00.000000+0000")
    r3 = make_sample_row(timestamp="2025-01-01T00:00:00.000000+0000")
    write_test_csv(csv_file, [r1, r2, r3])

    config = LoaderConfig(input_dir=csv_file.parent, output_dir=out_dir, flatline_threshold_intervals=10)
    loader = AirWatchLoader(config)
    report = loader.run()

    assert report.total_accepted_rows == 3

    # Query back using DuckDB
    con = duckdb.connect()
    parquet_glob = str(out_dir / "observations" / "*" / "*" / "*.parquet").replace("\\", "/")
    res = con.execute(f"SELECT station_id, year, count(*) FROM read_parquet('{parquet_glob}', hive_partitioning=1) GROUP BY station_id, year ORDER BY year").fetchall()

    assert len(res) == 2
    assert res[0] == ("site_5810", 2024, 2)
    assert res[1] == ("site_5810", 2025, 1)


def test_16_second_run_produces_identical_results(tmp_path):
    """Test 16: Re-running the pipeline on identical raw sources produces identical results."""
    csv_file = tmp_path / "in" / "test_station.csv"
    csv_file.parent.mkdir(parents=True)
    out_dir1 = tmp_path / "out1"
    out_dir2 = tmp_path / "out2"

    r1 = make_sample_row(timestamp="2024-01-01T00:00:00.000000+0000")
    r2 = make_sample_row(timestamp="2024-01-01T00:15:00.000000+0000")
    write_test_csv(csv_file, [r1, r2])

    loader1 = AirWatchLoader(LoaderConfig(input_dir=csv_file.parent, output_dir=out_dir1, flatline_threshold_intervals=10))
    report1 = loader1.run()

    loader2 = AirWatchLoader(LoaderConfig(input_dir=csv_file.parent, output_dir=out_dir2, flatline_threshold_intervals=10))
    report2 = loader2.run()

    assert report1.total_accepted_rows == report2.total_accepted_rows
    assert len(report1.stations_processed) == len(report2.stations_processed)
    assert len(loader1.events) == len(loader2.events)

    events1 = [e.to_dict() for e in loader1.events]
    events2 = [e.to_dict() for e in loader2.events]
    assert events1 == events2
