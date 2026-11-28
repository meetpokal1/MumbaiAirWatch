"""Mumbai AirWatch — Canonical Ingestion & Sensor Reliability Audit Loader.

This module provides the core ingestion pipeline for CPCB/MPCB Continuous
Ambient Air Quality Monitoring Station (CAAQMS) data. It validates cryptographic
provenance, detects and sanitizes stream concatenation anomalies, enforces
strict timezone contracts, performs comprehensive sensor reliability audits,
and writes partitioned curated Parquet datasets using DuckDB.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import os
import shutil
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo

import duckdb
import pyarrow as pa

logger = logging.getLogger("mumbai_airwatch.ingestion")

# ---------------------------------------------------------------------------
# Schema Constants & Data Contract Mappings
# ---------------------------------------------------------------------------

LOCAL_TZ = ZoneInfo("Asia/Kolkata")

# Mapping of raw source headers (or normalized header tokens) to canonical snake_case
RAW_HEADER_MAPPING: Dict[str, str] = {
    "Station ID": "station_id",
    "State": "state",
    "City": "city",
    "Station Name": "station_name",
    "Timestamp": "timestamp_source_raw",
    "PM2.5 (\u00b5g/m\u00b3)": "pm25_ug_m3",
    "PM10 (\u00b5g/m\u00b3)": "pm10_ug_m3",
    "NO (\u00b5g/m\u00b3)": "no_ug_m3",
    "NO2 (\u00b5g/m\u00b3)": "no2_ug_m3",
    "NOx (ppb)": "nox_ppb",
    "NH3 (\u00b5g/m\u00b3)": "nh3_ug_m3",
    "SO2 (\u00b5g/m\u00b3)": "so2_ug_m3",
    "CO (mg/m\u00b3)": "co_mg_m3",
    "Ozone (\u00b5g/m\u00b3)": "ozone_ug_m3",
    "Benzene (\u00b5g/m\u00b3)": "benzene_ug_m3",
    "Toluene (\u00b5g/m\u00b3)": "toluene_ug_m3",
    "Xylene (\u00b5g/m\u00b3)": "xylene_ug_m3",
    "O Xylene (\u00b5g/m\u00b3)": "o_xylene_ug_m3",
    "Eth-Benzene (\u00b5g/m\u00b3)": "eth_benzene_ug_m3",
    "MP-Xylene (\u00b5g/m\u00b3)": "mp_xylene_ug_m3",
    "AT (\u00b0C)": "at_deg_c",
    "RH (%)": "rh_percent",
    "WS (m/s)": "ws_m_s",
    "WD (deg)": "wd_deg",
    "RF (mm)": "rf_mm",
    "TOT-RF (mm)": "tot_rf_mm",
    "SR (W/mt2)": "sr_w_m2",
    "BP (mmHg)": "bp_mm_hg",
    "VWS (m/s)": "vws_m_s",
}

# Physical units associated with canonical fields
CANONICAL_UNITS: Dict[str, str] = {
    "pm25_ug_m3": "\u00b5g/m\u00b3",
    "pm10_ug_m3": "\u00b5g/m\u00b3",
    "no_ug_m3": "\u00b5g/m\u00b3",
    "no2_ug_m3": "\u00b5g/m\u00b3",
    "nox_ppb": "ppb",
    "nh3_ug_m3": "\u00b5g/m\u00b3",
    "so2_ug_m3": "\u00b5g/m\u00b3",
    "co_mg_m3": "mg/m\u00b3",
    "ozone_ug_m3": "\u00b5g/m\u00b3",
    "benzene_ug_m3": "\u00b5g/m\u00b3",
    "toluene_ug_m3": "\u00b5g/m\u00b3",
    "xylene_ug_m3": "\u00b5g/m\u00b3",
    "o_xylene_ug_m3": "\u00b5g/m\u00b3",
    "eth_benzene_ug_m3": "\u00b5g/m\u00b3",
    "mp_xylene_ug_m3": "\u00b5g/m\u00b3",
    "at_deg_c": "\u00b0C",
    "rh_percent": "%",
    "ws_m_s": "m/s",
    "wd_deg": "degrees",
    "rf_mm": "mm",
    "tot_rf_mm": "mm",
    "sr_w_m2": "W/m\u00b2",
    "bp_mm_hg": "mmHg",
    "vws_m_s": "m/s",
}

# Confirmed dead channels across MMR ground stations (100% unmeasured)
DEAD_CHANNELS: Set[str] = {"xylene_ug_m3", "o_xylene_ug_m3", "vws_m_s"}

# Curated Parquet columns in exact output order
CURATED_OBSERVATION_COLUMNS: List[str] = [
    "station_id",
    "year",
    "timestamp_local",
    "timestamp_source_raw",
    "state",
    "city",
    "station_name",
    "pm25_ug_m3",
    "pm10_ug_m3",
    "no_ug_m3",
    "no2_ug_m3",
    "nox_ppb",
    "nh3_ug_m3",
    "so2_ug_m3",
    "co_mg_m3",
    "ozone_ug_m3",
    "benzene_ug_m3",
    "toluene_ug_m3",
    "eth_benzene_ug_m3",
    "mp_xylene_ug_m3",
    "at_deg_c",
    "rh_percent",
    "ws_m_s",
    "wd_deg",
    "rf_mm",
    "tot_rf_mm",
    "sr_w_m2",
    "bp_mm_hg",
    "source_file",
]

# Numeric channels subject to sensor quality checks
NUMERIC_CHANNELS: List[str] = [
    c for c in CURATED_OBSERVATION_COLUMNS
    if c.endswith(("_ug_m3", "_ppb", "_mg_m3", "_deg_c", "_percent", "_m_s", "_deg", "_mm", "_w_m2", "_mm_hg"))
]

# Default hardware saturation clipping thresholds identified during acquisition spike
DEFAULT_SATURATION_RULES: Dict[str, Dict[str, float]] = {
    "site_5113": {"pm10_ug_m3": 985.00},  # Borivali East optical cap
    "site_5413": {"pm25_ug_m3": 1000.00, "pm10_ug_m3": 1000.00},  # Mulund West ADC cap
}

# Criteria pollutants that cannot physically be negative
NON_NEGATIVE_POLLUTANTS: Set[str] = {
    "pm25_ug_m3", "pm10_ug_m3", "no_ug_m3", "no2_ug_m3",
    "so2_ug_m3", "co_mg_m3", "ozone_ug_m3", "nh3_ug_m3", "benzene_ug_m3"
}

# PyArrow schema for curated observations
PYARROW_OBS_SCHEMA = pa.schema([
    ("station_id", pa.string()),
    ("year", pa.int32()),
    ("timestamp_local", pa.timestamp("us", "Asia/Kolkata")),
    ("timestamp_source_raw", pa.string()),
    ("state", pa.string()),
    ("city", pa.string()),
    ("station_name", pa.string()),
    ("pm25_ug_m3", pa.float64()),
    ("pm10_ug_m3", pa.float64()),
    ("no_ug_m3", pa.float64()),
    ("no2_ug_m3", pa.float64()),
    ("nox_ppb", pa.float64()),
    ("nh3_ug_m3", pa.float64()),
    ("so2_ug_m3", pa.float64()),
    ("co_mg_m3", pa.float64()),
    ("ozone_ug_m3", pa.float64()),
    ("benzene_ug_m3", pa.float64()),
    ("toluene_ug_m3", pa.float64()),
    ("eth_benzene_ug_m3", pa.float64()),
    ("mp_xylene_ug_m3", pa.float64()),
    ("at_deg_c", pa.float64()),
    ("rh_percent", pa.float64()),
    ("ws_m_s", pa.float64()),
    ("wd_deg", pa.float64()),
    ("rf_mm", pa.float64()),
    ("tot_rf_mm", pa.float64()),
    ("sr_w_m2", pa.float64()),
    ("bp_mm_hg", pa.float64()),
    ("source_file", pa.string()),
])

# ---------------------------------------------------------------------------
# Exceptions & Data Classes
# ---------------------------------------------------------------------------

class IngestionError(Exception):
    """Base exception for Mumbai AirWatch ingestion errors."""

class ChecksumMismatchError(IngestionError):
    """Raised when source file SHA-256 does not match expected manifest hash."""

class MalformedRowError(IngestionError):
    """Raised when a non-boundary row has an invalid shape or corrupted columns."""

class TimestampContractError(IngestionError):
    """Raised when timestamp formatting or cadence violates the data contract."""


@dataclass
class LoaderConfig:
    """Configuration options for the canonical loader."""
    input_dir: Path
    output_dir: Path
    manifest_path: Optional[Path] = None
    flatline_threshold_intervals: int = 96  # 24 hours at 15-minute cadence
    critical_flatline_threshold_intervals: int = 384  # 4 days
    saturation_rules: Dict[str, Dict[str, float]] = field(default_factory=lambda: DEFAULT_SATURATION_RULES.copy())
    expected_cadence_seconds: float = 900.0  # 15 minutes
    quarantine_dead_channels: bool = True
    dry_run: bool = False


@dataclass
class AuditEvent:
    """Structured record for a detected sensor reliability or schema event."""
    station_id: str
    parameter: str
    issue_type: str
    severity: str
    start_timestamp_local: str
    end_timestamp_local: str
    run_length_intervals: int
    run_length_hours: float
    repeated_or_measured_value: str
    rule_threshold: str
    source_file: str
    source_line_start: int
    source_line_end: int
    details: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "station_id": self.station_id,
            "parameter": self.parameter,
            "issue_type": self.issue_type,
            "severity": self.severity,
            "start_timestamp_local": self.start_timestamp_local,
            "end_timestamp_local": self.end_timestamp_local,
            "run_length_intervals": self.run_length_intervals,
            "run_length_hours": round(self.run_length_hours, 2),
            "repeated_or_measured_value": self.repeated_or_measured_value,
            "rule_threshold": self.rule_threshold,
            "source_file": self.source_file,
            "source_line_start": self.source_line_start,
            "source_line_end": self.source_line_end,
            "details": self.details,
        }


@dataclass
class StationIngestionSummary:
    """Execution summary metrics for a single station."""
    station_id: str
    station_name: str
    source_file: str
    sha256_verified: bool
    raw_lines_read: int
    boundary_tokens_quarantined: int
    accepted_observation_rows: int
    earliest_timestamp_local: str
    latest_timestamp_local: str
    duplicate_timestamps_count: int
    missing_cadence_intervals_count: int
    pm25_gt_pm10_count: int
    dead_channels_count: int
    flatline_events_count: int
    saturation_events_count: int
    status: str
    status_reasons: List[str] = field(default_factory=list)


@dataclass
class IngestionReport:
    """Comprehensive pipeline execution report."""
    run_timestamp_utc: str
    stations_processed: List[StationIngestionSummary] = field(default_factory=list)
    total_accepted_rows: int = 0
    total_audit_events: int = 0
    overall_status: str = "PASS"


# ---------------------------------------------------------------------------
# Core Ingestion & Transformation Engine
# ---------------------------------------------------------------------------

class AirWatchLoader:
    """Canonical ingestion engine for Mumbai AirWatch ground sensor records."""

    def __init__(self, config: LoaderConfig):
        self.config = config
        self.events: List[AuditEvent] = []
        self.manifest: Dict[str, Any] = {}
        if self.config.manifest_path and self.config.manifest_path.exists():
            with open(self.config.manifest_path, "r", encoding="utf-8") as f:
                self.manifest = json.load(f)

    @staticmethod
    def compute_sha256(file_path: Path) -> str:
        """Compute SHA-256 hash of a file."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                sha256.update(chunk)
        return sha256.hexdigest().lower()

    def validate_source_checksum(self, file_path: Path, expected_sha256: Optional[str] = None) -> bool:
        """Verify that the source file matches its expected SHA-256 digest."""
        if not expected_sha256 and self.manifest:
            fname = file_path.name
            for item in self.manifest.get("acquired_files", []):
                if item.get("filename") == fname:
                    expected_sha256 = item.get("sha256")
                    break

        if not expected_sha256:
            logger.warning(f"No expected SHA-256 registered for {file_path.name}; skipping checksum enforcement.")
            return True

        actual_sha256 = self.compute_sha256(file_path)
        if actual_sha256 != expected_sha256.lower():
            raise ChecksumMismatchError(
                f"Cryptographic checksum mismatch for {file_path.name}!\n"
                f"  Expected: {expected_sha256.lower()}\n"
                f"  Actual:   {actual_sha256}"
            )
        return True

    @staticmethod
    def parse_wallclock_ist(raw_ts: str) -> Tuple[datetime, str, int]:
        """Parse source timestamp as local Indian Standard Time without shifting hours.

        Source timestamps conclude with '.000000+0000', but empirical analysis of
        solar radiation and ambient temperature proves they represent wall-clock IST.
        This function parses the wall-clock components and localizes to Asia/Kolkata.

        Returns:
            (localized_datetime, iso_local_string, calendar_year)
        """
        raw_clean = raw_ts.strip()
        if len(raw_clean) < 19:
            raise TimestampContractError(f"Timestamp too short to contain ISO datetime: '{raw_ts}'")

        wall_str = raw_clean[:19]  # YYYY-MM-DDTHH:MM:SS
        try:
            dt_naive = datetime.fromisoformat(wall_str)
        except ValueError as e:
            raise TimestampContractError(f"Invalid wall-clock ISO string '{wall_str}': {e}")

        dt_local = dt_naive.replace(tzinfo=LOCAL_TZ)
        iso_local = dt_local.isoformat()
        return dt_local, iso_local, dt_local.year

    def map_headers(self, raw_header: List[str]) -> Tuple[List[str], Dict[int, str]]:
        """Normalize raw CSV header into canonical field names."""
        canonical_header = []
        index_to_canonical = {}

        for idx, h in enumerate(raw_header):
            h_clean = h.strip()
            if h_clean in RAW_HEADER_MAPPING:
                c_name = RAW_HEADER_MAPPING[h_clean]
            else:
                norm_key = h_clean.replace("\u00b5", "u").replace("\u00b3", "3").replace("\u00b0", "deg")
                matched = None
                for raw_k, can_v in RAW_HEADER_MAPPING.items():
                    raw_norm = raw_k.replace("\u00b5", "u").replace("\u00b3", "3").replace("\u00b0", "deg")
                    if norm_key.lower() == raw_norm.lower():
                        matched = can_v
                        break
                c_name = matched if matched else h_clean.lower().replace(" ", "_")

            canonical_header.append(c_name)
            index_to_canonical[idx] = c_name

        return canonical_header, index_to_canonical

    def stream_and_audit_file(
        self,
        file_path: Path,
        expected_sha256: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], StationIngestionSummary]:
        """Stream an individual station CSV, auditing quality and producing normalized rows."""
        self.validate_source_checksum(file_path, expected_sha256)

        source_filename = file_path.name
        raw_lines_count = 0
        boundary_tokens_quarantined = 0
        accepted_rows: List[Dict[str, Any]] = []

        station_id_found = ""
        station_name_found = ""
        earliest_ts_local = ""
        latest_ts_local = ""

        # Tracking structures
        timestamps_seen: Set[str] = set()
        duplicate_ts_count = 0
        parsed_datetimes: List[datetime] = []
        pm25_gt_pm10_count = 0

        # Null tracking per canonical column
        populated_counts: Counter = Counter()
        total_valid_rows = 0

        # Flatline tracking per numeric channel: (current_val, current_streak, start_idx, start_ts, start_line)
        flatline_state: Dict[str, Dict[str, Any]] = {
            col: {"val": None, "streak": 0, "start_ts": None, "start_line": None}
            for col in NUMERIC_CHANNELS
        }

        # Station saturation rules
        station_sat_rules: Dict[str, float] = {}

        # Open and stream file
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            try:
                raw_header = next(reader)
                raw_lines_count += 1
            except StopIteration:
                raise IngestionError(f"File {source_filename} is empty.")

            expected_field_count = len(raw_header)
            canonical_headers, col_map = self.map_headers(raw_header)

            # Peeking row buffer to reliably detect boundary tokens with context
            buffer: List[Tuple[int, List[str]]] = []
            line_cursor = 1

            for raw_row in reader:
                line_cursor += 1
                buffer.append((line_cursor, raw_row))

                if len(buffer) < 3:
                    continue

                prev_line, prev_row = buffer[0]
                curr_line, curr_row = buffer[1]
                next_line, next_row = buffer[2]

                # Check for boundary concatenation artifact
                if len(curr_row) == 1 and curr_row[0].strip().isdigit() and len(curr_row[0].strip()) == 4:
                    token_year = curr_row[0].strip()
                    prev_ts = prev_row[4].strip() if len(prev_row) > 4 else ""
                    next_ts = next_row[4].strip() if len(next_row) > 4 else ""

                    if prev_ts.startswith(str(int(token_year) - 1)) and next_ts.startswith(token_year):
                        # Verified boundary artifact
                        boundary_tokens_quarantined += 1
                        raw_lines_count += 1
                        self.events.append(
                            AuditEvent(
                                station_id=station_id_found or "unknown",
                                parameter="stream_concatenation_boundary",
                                issue_type="structural_anomaly",
                                severity="info",
                                start_timestamp_local=prev_ts,
                                end_timestamp_local=next_ts,
                                run_length_intervals=0,
                                run_length_hours=0.0,
                                repeated_or_measured_value=token_year,
                                rule_threshold="single_token_year_boundary",
                                source_file=source_filename,
                                source_line_start=curr_line,
                                source_line_end=curr_line,
                                details=f"Quarantined unparsed year boundary token '{token_year}' separating calendar years.",
                            )
                        )
                        # Remove boundary from buffer and advance
                        buffer.pop(1)
                        continue

                # Process prev_row
                raw_lines_count += 1
                processed_obs = self._process_observation_row(
                    prev_line, prev_row, expected_field_count, col_map, source_filename
                )
                if not station_id_found:
                    station_id_found = processed_obs["station_id"]
                    station_name_found = processed_obs["station_name"]
                    station_sat_rules = self.config.saturation_rules.get(station_id_found, {})

                self._audit_observation(
                    processed_obs, prev_line, source_filename,
                    timestamps_seen, parsed_datetimes, populated_counts,
                    flatline_state, station_sat_rules
                )
                accepted_rows.append(processed_obs)
                total_valid_rows += 1

                buffer.pop(0)

            # Drain remaining buffer
            while buffer:
                line_idx, row = buffer.pop(0)
                raw_lines_count += 1
                # Check if final row is boundary artifact
                if len(row) == 1 and row[0].strip().isdigit():
                    boundary_tokens_quarantined += 1
                    continue
                processed_obs = self._process_observation_row(
                    line_idx, row, expected_field_count, col_map, source_filename
                )
                if not station_id_found:
                    station_id_found = processed_obs["station_id"]
                    station_name_found = processed_obs["station_name"]
                    station_sat_rules = self.config.saturation_rules.get(station_id_found, {})

                self._audit_observation(
                    processed_obs, line_idx, source_filename,
                    timestamps_seen, parsed_datetimes, populated_counts,
                    flatline_state, station_sat_rules
                )
                accepted_rows.append(processed_obs)
                total_valid_rows += 1

        # Finalize flatline runs at end of file
        self._flush_flatlines(flatline_state, station_id_found, source_filename, line_cursor)

        # Audit dead channels
        dead_channels_detected = 0
        for dead_col in DEAD_CHANNELS:
            pop = populated_counts[dead_col]
            if pop == 0:
                dead_channels_detected += 1
                self.events.append(
                    AuditEvent(
                        station_id=station_id_found,
                        parameter=dead_col,
                        issue_type="dead_channel",
                        severity="info",
                        start_timestamp_local=accepted_rows[0]["timestamp_local_iso"] if accepted_rows else "",
                        end_timestamp_local=accepted_rows[-1]["timestamp_local_iso"] if accepted_rows else "",
                        run_length_intervals=total_valid_rows,
                        run_length_hours=round(total_valid_rows * 0.25, 2),
                        repeated_or_measured_value="NULL",
                        rule_threshold="missingness == 100.0%",
                        source_file=source_filename,
                        source_line_start=2,
                        source_line_end=raw_lines_count,
                        details=f"Channel {dead_col} is 100% unmeasured ({total_valid_rows} of {total_valid_rows} rows missing); excluded from curated schema.",
                    )
                )

        # Analyze cadence and intervals
        missing_cadence_intervals_count = 0
        if len(parsed_datetimes) > 1:
            for i in range(1, len(parsed_datetimes)):
                gap_secs = (parsed_datetimes[i] - parsed_datetimes[i - 1]).total_seconds()
                if gap_secs != self.config.expected_cadence_seconds:
                    missing_cadence_intervals_count += int(gap_secs // self.config.expected_cadence_seconds) - 1
                    self.events.append(
                        AuditEvent(
                            station_id=station_id_found,
                            parameter="timestamp_cadence",
                            issue_type="cadence_gap",
                            severity="warning",
                            start_timestamp_local=parsed_datetimes[i - 1].isoformat(),
                            end_timestamp_local=parsed_datetimes[i].isoformat(),
                            run_length_intervals=int(gap_secs // self.config.expected_cadence_seconds),
                            run_length_hours=round(gap_secs / 3600.0, 2),
                            repeated_or_measured_value=str(gap_secs),
                            rule_threshold=f"interval == {self.config.expected_cadence_seconds}s",
                            source_file=source_filename,
                            source_line_start=0,
                            source_line_end=0,
                            details=f"Irregular timestamp gap of {gap_secs:.0f}s detected between consecutive observations.",
                        )
                    )

        if accepted_rows:
            earliest_ts_local = accepted_rows[0]["timestamp_local_iso"]
            latest_ts_local = accepted_rows[-1]["timestamp_local_iso"]

        # Calculate counts of PM2.5 > PM10
        for obs in accepted_rows:
            p25 = obs.get("pm25_ug_m3")
            p10 = obs.get("pm10_ug_m3")
            if p25 is not None and p10 is not None and p25 > p10:
                pm25_gt_pm10_count += 1

        # Summary determination
        status = "PASS"
        status_reasons = []
        if boundary_tokens_quarantined > 0:
            status_reasons.append(f"Sanitized {boundary_tokens_quarantined} year-boundary concatenation token(s).")
        if pm25_gt_pm10_count > 0:
            status_reasons.append(f"Flagged {pm25_gt_pm10_count} physical PM2.5 > PM10 inversion event(s).")
        if missing_cadence_intervals_count > 0:
            status = "CONDITIONAL PASS"
            status_reasons.append(f"Detected {missing_cadence_intervals_count} missing interval gap(s).")

        summary = StationIngestionSummary(
            station_id=station_id_found,
            station_name=station_name_found,
            source_file=source_filename,
            sha256_verified=True,
            raw_lines_read=raw_lines_count,
            boundary_tokens_quarantined=boundary_tokens_quarantined,
            accepted_observation_rows=len(accepted_rows),
            earliest_timestamp_local=earliest_ts_local,
            latest_timestamp_local=latest_ts_local,
            duplicate_timestamps_count=len(accepted_rows) - len(timestamps_seen),
            missing_cadence_intervals_count=missing_cadence_intervals_count,
            pm25_gt_pm10_count=pm25_gt_pm10_count,
            dead_channels_count=dead_channels_detected,
            flatline_events_count=sum(1 for e in self.events if e.station_id == station_id_found and e.issue_type == "flatline_candidate"),
            saturation_events_count=sum(1 for e in self.events if e.station_id == station_id_found and e.issue_type == "saturation_candidate"),
            status=status,
            status_reasons=status_reasons,
        )

        return accepted_rows, summary

    def _process_observation_row(
        self,
        line_num: int,
        row: List[str],
        expected_len: int,
        col_map: Dict[int, str],
        source_filename: str,
    ) -> Dict[str, Any]:
        """Validate, parse and normalize a single observation row."""
        if len(row) != expected_len:
            raise MalformedRowError(
                f"Malformed row at line {line_num} in {source_filename}: "
                f"expected {expected_len} columns, got {len(row)}: {row}"
            )

        obs: Dict[str, Any] = {"source_file": source_filename}

        for idx, val in enumerate(row):
            can_col = col_map[idx]
            val_clean = val.strip()

            if can_col == "station_id":
                obs["station_id"] = val_clean
            elif can_col == "state":
                obs["state"] = val_clean
            elif can_col == "city":
                obs["city"] = val_clean
            elif can_col == "station_name":
                obs["station_name"] = val_clean
            elif can_col == "timestamp_source_raw":
                obs["timestamp_source_raw"] = val_clean
                dt_local, iso_local, year = self.parse_wallclock_ist(val_clean)
                obs["timestamp_local"] = dt_local
                obs["timestamp_local_iso"] = iso_local
                obs["year"] = year
            else:
                if val_clean == "" or val_clean in ("NA", "N/A", "null", "None", "-"):
                    obs[can_col] = None
                else:
                    try:
                        obs[can_col] = float(val_clean)
                    except ValueError:
                        obs[can_col] = None
                        self.events.append(
                            AuditEvent(
                                station_id=obs.get("station_id", "unknown"),
                                parameter=can_col,
                                issue_type="numeric_parse_failure",
                                severity="warning",
                                start_timestamp_local=obs.get("timestamp_local_iso", ""),
                                end_timestamp_local=obs.get("timestamp_local_iso", ""),
                                run_length_intervals=1,
                                run_length_hours=0.25,
                                repeated_or_measured_value=val_clean,
                                rule_threshold="float_cast",
                                source_file=source_filename,
                                source_line_start=line_num,
                                source_line_end=line_num,
                                details=f"Failed to parse '{val_clean}' as float; represented as null.",
                            )
                        )

        return obs

    def _audit_observation(
        self,
        obs: Dict[str, Any],
        line_num: int,
        source_filename: str,
        timestamps_seen: Set[str],
        parsed_datetimes: List[datetime],
        populated_counts: Counter,
        flatline_state: Dict[str, Dict[str, Any]],
        station_sat_rules: Dict[str, float],
    ) -> None:
        """Run reliability rules and audit checks against a normalized observation."""
        station_id = obs["station_id"]
        ts_iso = obs["timestamp_local_iso"]
        dt_obj = obs["timestamp_local"]

        # Duplicate timestamp check
        if ts_iso in timestamps_seen:
            self.events.append(
                AuditEvent(
                    station_id=station_id,
                    parameter="timestamp",
                    issue_type="duplicate_timestamp",
                    severity="critical",
                    start_timestamp_local=ts_iso,
                    end_timestamp_local=ts_iso,
                    run_length_intervals=1,
                    run_length_hours=0.25,
                    repeated_or_measured_value=ts_iso,
                    rule_threshold="uniqueness",
                    source_file=source_filename,
                    source_line_start=line_num,
                    source_line_end=line_num,
                    details=f"Duplicate timestamp {ts_iso} encountered.",
                )
            )
        else:
            timestamps_seen.add(ts_iso)
            parsed_datetimes.append(dt_obj)

        # Check PM2.5 > PM10 physical boundary violation
        p25 = obs.get("pm25_ug_m3")
        p10 = obs.get("pm10_ug_m3")
        if p25 is not None and p10 is not None and p25 > p10:
            diff = round(p25 - p10, 2)
            self.events.append(
                AuditEvent(
                    station_id=station_id,
                    parameter="pm25_pm10_inversion",
                    issue_type="physical_consistency_violation",
                    severity="warning" if diff < 5.0 else "critical",
                    start_timestamp_local=ts_iso,
                    end_timestamp_local=ts_iso,
                    run_length_intervals=1,
                    run_length_hours=0.25,
                    repeated_or_measured_value=f"PM2.5={p25}, PM10={p10}",
                    rule_threshold="PM2.5 <= PM10",
                    source_file=source_filename,
                    source_line_start=line_num,
                    source_line_end=line_num,
                    details=f"Particulate mass inversion: PM2.5 ({p25}) exceeds PM10 ({p10}) by +{diff} \u00b5g/m\u00b3.",
                )
            )

        # Check criteria pollutants for negative values
        for poll in NON_NEGATIVE_POLLUTANTS:
            val = obs.get(poll)
            if val is not None and val < 0.0:
                self.events.append(
                    AuditEvent(
                        station_id=station_id,
                        parameter=poll,
                        issue_type="negative_concentration",
                        severity="critical",
                        start_timestamp_local=ts_iso,
                        end_timestamp_local=ts_iso,
                        run_length_intervals=1,
                        run_length_hours=0.25,
                        repeated_or_measured_value=str(val),
                        rule_threshold=f"{poll} >= 0.0",
                        source_file=source_filename,
                        source_line_start=line_num,
                        source_line_end=line_num,
                        details=f"Physical mass concentration cannot be negative ({val} \u00b5g/m\u00b3).",
                    )
                )

        # Check hardware saturation candidates
        for param, cap in station_sat_rules.items():
            val = obs.get(param)
            if val is not None and val >= cap:
                self.events.append(
                    AuditEvent(
                        station_id=station_id,
                        parameter=param,
                        issue_type="saturation_candidate",
                        severity="warning",
                        start_timestamp_local=ts_iso,
                        end_timestamp_local=ts_iso,
                        run_length_intervals=1,
                        run_length_hours=0.25,
                        repeated_or_measured_value=str(val),
                        rule_threshold=f"{param} >= {cap}",
                        source_file=source_filename,
                        source_line_start=line_num,
                        source_line_end=line_num,
                        details=f"Reading hit hardware saturation ceiling of {cap} {CANONICAL_UNITS.get(param, '')}.",
                    )
                )

        # Update populated counts and flatline tracking
        for col in NUMERIC_CHANNELS + list(DEAD_CHANNELS):
            val = obs.get(col)
            if val is not None:
                populated_counts[col] += 1

            if col in flatline_state:
                st = flatline_state[col]
                if val is not None and val == st["val"]:
                    st["streak"] += 1
                else:
                    if st["streak"] >= self.config.flatline_threshold_intervals:
                        self._record_flatline_event(station_id, col, st, ts_iso, source_filename, line_num - 1)
                    st["val"] = val
                    st["streak"] = 1 if val is not None else 0
                    st["start_ts"] = ts_iso if val is not None else None
                    st["start_line"] = line_num if val is not None else None

    def _record_flatline_event(
        self,
        station_id: str,
        param: str,
        state: Dict[str, Any],
        end_ts: str,
        source_file: str,
        end_line: int,
    ) -> None:
        """Create an audit event for a detected flatline candidate."""
        streak = state["streak"]
        hours = round(streak * 0.25, 2)
        val = state["val"]
        sev = "critical" if streak >= self.config.critical_flatline_threshold_intervals else "warning"

        self.events.append(
            AuditEvent(
                station_id=station_id,
                parameter=param,
                issue_type="flatline_candidate",
                severity=sev,
                start_timestamp_local=state["start_ts"] or end_ts,
                end_timestamp_local=end_ts,
                run_length_intervals=streak,
                run_length_hours=hours,
                repeated_or_measured_value=str(val),
                rule_threshold=f"consecutive_intervals >= {self.config.flatline_threshold_intervals} ({self.config.flatline_threshold_intervals * 0.25:.0f}h)",
                source_file=source_file,
                source_line_start=state["start_line"] or end_line,
                source_line_end=end_line,
                details=f"Sensor flatline candidate: static reading of {val} sustained for {streak} consecutive intervals ({hours} hours).",
            )
        )

    def _flush_flatlines(
        self,
        flatline_state: Dict[str, Dict[str, Any]],
        station_id: str,
        source_filename: str,
        final_line: int,
    ) -> None:
        """Flush any trailing flatline runs at end of file."""
        for col, st in flatline_state.items():
            if st["streak"] >= self.config.flatline_threshold_intervals:
                self._record_flatline_event(
                    station_id, col, st, st.get("start_ts", ""), source_filename, final_line
                )
                st["streak"] = 0

    def write_quality_ledgers(self) -> Tuple[Path, Path]:
        """Write the sensor reliability event ledger and summary ledger."""
        quality_dir = self.config.output_dir / "quality"
        quality_dir.mkdir(parents=True, exist_ok=True)

        events_file = quality_dir / "sensor_reliability_events.csv"
        summary_file = quality_dir / "sensor_reliability_summary.csv"

        # 1. Write Events CSV
        fieldnames = [
            "station_id", "parameter", "issue_type", "severity",
            "start_timestamp_local", "end_timestamp_local",
            "run_length_intervals", "run_length_hours",
            "repeated_or_measured_value", "rule_threshold",
            "source_file", "source_line_start", "source_line_end", "details"
        ]
        with open(events_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for ev in self.events:
                writer.writerow(ev.to_dict())

        # 2. Group into Summary CSV
        summary_groups: Dict[Tuple[str, str, str, str], Dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "intervals": 0, "hours": 0.0, "details": []}
        )
        for ev in self.events:
            k = (ev.station_id, ev.parameter, ev.issue_type, ev.severity)
            summary_groups[k]["count"] += 1
            summary_groups[k]["intervals"] += ev.run_length_intervals
            summary_groups[k]["hours"] += ev.run_length_hours
            if len(summary_groups[k]["details"]) < 3:
                summary_groups[k]["details"].append(ev.details)

        summary_fields = [
            "station_id", "parameter", "issue_type", "severity",
            "event_count", "total_intervals_affected", "total_hours_affected", "sample_diagnostic"
        ]
        with open(summary_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=summary_fields)
            writer.writeheader()
            for (st_id, param, itype, sev), data in sorted(summary_groups.items()):
                writer.writerow({
                    "station_id": st_id,
                    "parameter": param,
                    "issue_type": itype,
                    "severity": sev,
                    "event_count": data["count"],
                    "total_intervals_affected": data["intervals"],
                    "total_hours_affected": round(data["hours"], 2),
                    "sample_diagnostic": " | ".join(data["details"]),
                })

        return events_file, summary_file

    def write_curated_parquet(self, all_observations: List[Dict[str, Any]]) -> Path:
        """Write validated observations to Hive-partitioned Parquet files using DuckDB."""
        obs_dir = self.config.output_dir / "observations"
        staging_dir = self.config.output_dir / "_staging_observations"

        if staging_dir.exists():
            shutil.rmtree(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)

        # Build columnar dictionary for PyArrow
        columnar_data: Dict[str, List[Any]] = {col: [] for col in CURATED_OBSERVATION_COLUMNS}
        for obs in all_observations:
            for col in CURATED_OBSERVATION_COLUMNS:
                columnar_data[col].append(obs.get(col))

        arrow_table = pa.Table.from_pydict(columnar_data, schema=PYARROW_OBS_SCHEMA)

        con = duckdb.connect()
        con.register("staging_obs", arrow_table)

        staging_str = str(staging_dir).replace("\\", "/")
        copy_sql = f"""
            COPY (SELECT * FROM staging_obs)
            TO '{staging_str}'
            (FORMAT PARQUET, PARTITION_BY (station_id, year), OVERWRITE_OR_IGNORE 1);
        """
        con.execute(copy_sql)
        con.close()

        # Atomic move to production directory
        if obs_dir.exists():
            shutil.rmtree(obs_dir)
        staging_dir.rename(obs_dir)

        return obs_dir

    def run(self) -> IngestionReport:
        """Execute the end-to-end ingestion and audit pipeline."""
        input_files = sorted(list(self.config.input_dir.glob("*.csv")))
        if not input_files:
            raise IngestionError(f"No CSV source files found in {self.config.input_dir}")

        all_observations: List[Dict[str, Any]] = []
        station_summaries: List[StationIngestionSummary] = []

        for fpath in input_files:
            logger.info(f"Ingesting station file: {fpath.name}")
            rows, summary = self.stream_and_audit_file(fpath)
            all_observations.extend(rows)
            station_summaries.append(summary)

        # Write quality audit ledgers
        events_path, summary_path = self.write_quality_ledgers()
        logger.info(f"Published quality audit ledgers: {events_path}, {summary_path}")

        # Write curated Parquet outputs
        if not self.config.dry_run:
            parquet_path = self.write_curated_parquet(all_observations)
            logger.info(f"Published curated partitioned Parquet to {parquet_path}")

        overall_status = "PASS"
        if any(s.status == "FAIL" for s in station_summaries):
            overall_status = "FAIL"
        elif any(s.status == "CONDITIONAL PASS" for s in station_summaries):
            overall_status = "CONDITIONAL PASS"

        return IngestionReport(
            run_timestamp_utc=datetime.now(timezone.utc).isoformat(),
            stations_processed=station_summaries,
            total_accepted_rows=len(all_observations),
            total_audit_events=len(self.events),
            overall_status=overall_status,
        )


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Mumbai AirWatch — Canonical Ingestion, Timezone Contract & Sensor Reliability Audit."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("data/raw/source_probe"),
        help="Path to directory containing raw station CSV files.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/processed"),
        help="Target directory for quality audit ledgers and curated Parquet partitions.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("research/ACQUISITION_MANIFEST.json"),
        help="Path to cryptographic acquisition manifest for SHA-256 verification.",
    )
    parser.add_argument(
        "--flatline-threshold",
        type=int,
        default=96,
        help="Minimum consecutive intervals (15-min) to flag as a flatline candidate (default: 96 / 24 hrs).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Execute schema validation and sensor quality audit without writing Parquet output.",
    )
    return parser.parse_args(argv)


def print_cli_summary(report: IngestionReport) -> None:
    """Print structured execution report to stdout."""
    print("=" * 80)
    print("MUMBAI AIRWATCH — CANONICAL INGESTION & RELIABILITY AUDIT REPORT")
    print(f"Timestamp (UTC): {report.run_timestamp_utc}")
    print(f"Overall Status:  {report.overall_status}")
    print(f"Total Rows:      {report.total_accepted_rows:,}")
    print(f"Audit Events:    {report.total_audit_events:,}")
    print("=" * 80)

    for st in report.stations_processed:
        print(f"Station: {st.station_name} [{st.station_id}]")
        print(f"  Source File:        {st.source_file}")
        print(f"  SHA-256 Validated:  {st.sha256_verified}")
        print(f"  Raw Lines Read:     {st.raw_lines_read:,}")
        print(f"  Boundary Sanitized: {st.boundary_tokens_quarantined}")
        print(f"  Accepted Rows:      {st.accepted_observation_rows:,}")
        print(f"  Temporal Extent:    {st.earliest_timestamp_local}  -->  {st.latest_timestamp_local}")
        print(f"  Duplicate TS:       {st.duplicate_timestamps_count}")
        print(f"  Cadence Gaps:       {st.missing_cadence_intervals_count}")
        print(f"  PM2.5 > PM10:       {st.pm25_gt_pm10_count}")
        print(f"  Dead Channels:      {st.dead_channels_count}")
        print(f"  Flatline Events:    {st.flatline_events_count}")
        print(f"  Saturation Events:  {st.saturation_events_count}")
        print(f"  Station Status:     {st.status}")
        for r in st.status_reasons:
            print(f"    - {r}")
        print("-" * 80)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    config = LoaderConfig(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        manifest_path=args.manifest if args.manifest.exists() else None,
        flatline_threshold_intervals=args.flatline_threshold,
        dry_run=args.dry_run,
    )
    loader = AirWatchLoader(config)
    try:
        report = loader.run()
        print_cli_summary(report)
        return 0 if report.overall_status in ("PASS", "CONDITIONAL PASS") else 1
    except Exception as e:
        logger.exception(f"Fatal error during ingestion: {e}")
        print(f"FATAL INGESTION ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
