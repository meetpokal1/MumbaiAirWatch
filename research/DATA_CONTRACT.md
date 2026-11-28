# Mumbai AirWatch — Canonical Ingestion & Data Quality Contract

**Contract Version:** 1.0.0  
**Effective Date:** October 25, 2026  
**Auditor / Data Architect:** Antigravity Data Engineering  
**Target Ingestion Module:** `src/ingestion/loader.py`  
**Applicable Raw Sources:** CPCB/MPCB Continuous Ambient Air Quality Monitoring Station (CAAQMS) CSV files from OpenCity Mumbai collection (`mumbai-hourly-air-quality-reports`)

---

## 1. Provenance & Dataset Boundaries

### 1.1 Ingestion Scope
This contract governs the ingestion, schema normalization, quality auditing, and curated Parquet publication for the three representative monitoring stations acquired during the Phase 1 spike:

| Station Name | Station ID | Source File | Expected SHA-256 Checksum |
|---|---|---|---|
| **Bandra Kurla Complex** | `site_5810` | `data/raw/source_probe/mum-bandra-kurla-complex-mpcb-2024-25.csv` | `579e2e6f741ddcc81a257b9ba7bdc16d7bf3e0b526c6026eb8881276e342003a` |
| **Borivali East** | `site_5113` | `data/raw/source_probe/mum-borivali-east-mpcb-2024-25.csv` | `a523431c9b8afa9fcf8a4d3aabfca1beab1b73b8b5a95307a698bd5360a06717` |
| **Mulund West** | `site_5413` | `data/raw/source_probe/mum-mulund-west-mpcb-2024-25.csv` | `d1fcf48ddf31425f54be60ddd76b7eca1f5d37db6a9694837c7f6eb90af010dd` |

### 1.2 Immutability Constraint
All files in `data/raw/` are strictly read-only and immutable. Ingestion streams must read bytes without in-place modification, renaming, or deletion.

---

## 2. Temporal & Timezone Contract

### 2.1 Cadence and Temporal Extent
* **Nominal Cadence:** Exactly 900 seconds (15-minute continuous intervals).
* **Observation Count per Station:** Exactly 70,176 valid observation intervals spanning 731 calendar days:
  * 2024 (Leap Year): 366 days $\times$ 96 intervals/day = 35,136 intervals.
  * 2025 (Standard Year): 365 days $\times$ 96 intervals/day = 35,040 intervals.
* **Nominal Coverage:** `2024-01-01 00:00:00` through `2025-12-31 23:45:00`.
* **Zero Interval Gap Expectation:** Across valid data rows, the timestamp grid is continuous without duplicate timestamps or missing intervals.

### 2.2 Timezone Interpretation Contract
* **The Raw Phenomenon:** Source timestamp strings conclude with `.000000+0000` (e.g. `2024-01-01T00:00:00.000000+0000`), naively indicating UTC.
* **Empirical Validation:** As proven during the schema spike, diurnal Solar Radiation (`SR (W/mt2)`) peaks at **13:00 on the timestamp** ($438.42\ \text{W/m}^2$), and Ambient Temperature (`AT (°C)`) peaks at **12:00–14:00**. In Mumbai (longitude $\sim 72.88^\circ\text{E}$), solar noon occurs between 12:35 and 12:45 IST. If the recorded timestamp were true UTC, solar noon would appear at 07:05–07:15 UTC.
* **Mandated Policy:**
  1. The wall-clock component (`YYYY-MM-DDTHH:MM:SS`) is interpreted as **local Indian Standard Time (`Asia/Kolkata`, UTC+05:30)**.
  2. The timestamp parser must **not** shift the wall clock by +5 hours 30 minutes.
  3. The raw string is preserved intact in `timestamp_source_raw` (VARCHAR).
  4. The normalized timezone-aware timestamp is stored in `timestamp_local` (`TIMESTAMPTZ` with display in `Asia/Kolkata`).
  5. Calendar year is extracted as `year` (INT32) for Hive-style partitioning.

---

## 3. Canonical Schema Specification & Field Mappings

### 3.1 Field Mapping Register

| Raw Header Name | Canonical Field Name | Target Physical Type | Physical Unit | Category | Retention Policy |
|---|---|---|---|---|---|
| `Station ID` | `station_id` | VARCHAR | Categorical | Metadata | Retain in curated output |
| `State` | `state` | VARCHAR | Categorical | Metadata | Retain in curated output |
| `City` | `city` | VARCHAR | Categorical | Metadata | Retain in curated output |
| `Station Name` | `station_name` | VARCHAR | Categorical | Metadata | Retain in curated output |
| `Timestamp` | `timestamp_source_raw` | VARCHAR | ISO-8601 String | Temporal Provenance | Retain in curated output |
| *(Derived)* | `timestamp_local` | TIMESTAMPTZ | Datetime (Asia/Kolkata) | Primary Key / Index | Primary temporal dimension |
| *(Derived)* | `year` | INT32 | Calendar Year | Partition Key | Used for Hive partitioning |
| `PM2.5 (µg/m³)` | `pm25_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Criteria Particulate | Primary analytical metric |
| `PM10 (µg/m³)` | `pm10_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Criteria Particulate | Primary analytical metric |
| `NO (µg/m³)` | `no_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Gaseous Precursor | Retain in curated output |
| `NO2 (µg/m³)` | `no2_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Criteria Gas | Primary analytical metric |
| `NOx (ppb)` | `nox_ppb` | DOUBLE | ppb | Total Reactive Nitrogen | Retain in curated output |
| `NH3 (µg/m³)` | `nh3_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Criteria Gas | Retain in curated output |
| `SO2 (µg/m³)` | `so2_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Criteria Industrial Gas | Primary analytical metric |
| `CO (mg/m³)` | `co_mg_m3` | DOUBLE | $\text{mg/m}^3$ | Criteria Combustion Gas | Primary analytical metric |
| `Ozone (µg/m³)` | `ozone_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Criteria Oxidant | Primary analytical metric |
| `Benzene (µg/m³)` | `benzene_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Toxic VOC | Retain in curated output |
| `Toluene (µg/m³)` | `toluene_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Industrial VOC | Retain (BKC only) |
| `Xylene (µg/m³)` | `xylene_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Industrial VOC | **Dead Channel (Audit only)** |
| `O Xylene (µg/m³)` | `o_xylene_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Industrial VOC | **Dead Channel (Audit only)** |
| `Eth-Benzene (µg/m³)` | `eth_benzene_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Industrial VOC | Retain in curated output |
| `MP-Xylene (µg/m³)` | `mp_xylene_ug_m3` | DOUBLE | $\mu\text{g/m}^3$ | Industrial VOC | Retain in curated output |
| `AT (°C)` | `at_deg_c` | DOUBLE | $^\circ\text{C}$ | Ambient Temperature | Meteorology / Inversion model |
| `RH (%)` | `rh_percent` | DOUBLE | % (0–100) | Relative Humidity | Meteorology / Inversion model |
| `WS (m/s)` | `ws_m_s` | DOUBLE | m/s | Horizontal Wind Speed | Meteorology / Dispersion model |
| `WD (deg)` | `wd_deg` | DOUBLE | Degrees (0–360) | Wind Direction Azimuth | Meteorology / Dispersion model |
| `RF (mm)` | `rf_mm` | DOUBLE | mm | Incremental Rainfall | Meteorology / Washout model |
| `TOT-RF (mm)` | `tot_rf_mm` | DOUBLE | mm | Cumulative Rainfall | Retain in curated output |
| `SR (W/mt2)` | `sr_w_m2` | DOUBLE | $\text{W/m}^2$ | Solar Radiation | Meteorology / Photochemical |
| `BP (mmHg)` | `bp_mm_hg` | DOUBLE | mmHg | Barometric Pressure | Meteorology / Inversion model |
| `VWS (m/s)` | `vws_m_s` | DOUBLE | m/s | Vertical Wind Speed | **Dead Channel (Audit only)** |
| *(Derived)* | `source_file` | VARCHAR | Filename | Lineage Provenance | Retain in curated output |

### 3.2 Dead Channels Policy
* **Confirmed Dead Channels:** `Xylene (µg/m³)`, `O Xylene (µg/m³)`, and `VWS (m/s)` are confirmed **100.00% missing (0 populated records out of 70,176)** across all three stations.
* **Ingestion Handling:** Dead channels are audited, counted, and recorded in `sensor_reliability_summary.csv` under `issue_type='dead_channel'`. To maintain clean and performant analytical storage, they are excluded from the curated Parquet observation schema. Their exclusion is explicit and reproducible.

---

## 4. Structural Integrity & Concatenation Anomalies

### 4.1 Boundary Line Concatenation Rule
* **The Anomaly:** At line index 35,138 in all three raw files, a solitary unquoted string `2025` appears without commas or timestamps. This separates calendar year 2024 from 2025.
* **Detection & Quarantine Rule:**
  * The ingestion parser must inspect each line. If a row contains exactly 1 token equal to `2025`, and the previous record corresponds to `2024-12-31 23:45:00` while the subsequent record corresponds to `2025-01-01 00:00:00`, it is flagged as `malformed_boundary_token`.
  * It is recorded in the ingestion audit ledger with: `line_number=35138`, `raw_token="2025"`, `action="quarantined_from_stream"`.
  * The row is skipped in-memory; the source file remains untouched.
  * Any other malformed row (differing field count or unexpected tokens) must raise a fatal `IngestionSchemaError` and stop execution.

### 4.2 Null Value Conventions
* Source missing values are exclusively empty strings (`""`).
* Whitespace is trimmed.
* Empty strings are cast to SQL `NULL` / Python `None`.
* No sentinel string tokens (`NA`, `BDL`, `None`, `-`) exist in the raw files. If encountered in future files, they must be recorded in the audit ledger before nullification.

---

## 5. Sensor Reliability & Data Quality Audit Rules

Quality checks run during ingestion to populate the audit ledgers:
1. Event Ledger: `data/processed/quality/sensor_reliability_events.csv`
2. Summary Ledger: `data/processed/quality/sensor_reliability_summary.csv`

### Rule A: Flatline Candidate Detection (Repeated Value Runs)
* **Definition:** A continuous run of identical non-null float readings on a single monitoring channel.
* **Configurable Threshold:** Default `min_run_intervals = 96` (24 consecutive hours at 15-minute cadence).
* **Severity Levels:**
  * `warning`: $96 \le \text{intervals} < 384$ (24 to 96 hours).
  * `critical`: $\ge 384$ intervals ($>4$ consecutive days).
* **Reset Conditions:** Run terminates when the value changes, a null occurs, or the timestamp cadence is interrupted.
* **Event Grouping:** One audit record is emitted per continuous flatline episode, recording start time, end time, interval count, duration in hours, and the repeated value.

### Rule B: Hardware Saturation Clipping Candidates
* **Definition:** Readings that hit exact upper ADC hardware ceiling thresholds.
* **Configured Thresholds (from empirical spike findings):**
  * `site_5113` (Borivali East) `pm10_ug_m3`: Ceiling at $\mathbf{985.00\ \mu\text{g/m}^3}$.
  * `site_5413` (Mulund West) `pm25_ug_m3`: Ceiling at $\mathbf{1000.00\ \mu\text{g/m}^3}$.
  * `site_5413` (Mulund West) `pm10_ug_m3`: Ceiling at $\mathbf{1000.00\ \mu\text{g/m}^3}$.
* **Handling:** Observations are retained verbatim in the curated Parquet dataset (no winsorization or capping), but flagged in the quality audit ledger as `saturation_candidate`.

### Rule C: Physical Boundary Consistency ($PM_{2.5} > PM_{10}$)
* **Definition:** Co-reported observation where $PM_{2.5}$ concentration exceeds $PM_{10}$ concentration ($PM_{2.5} > PM_{10}$).
* **Physical Basis:** $PM_{2.5}$ is a physical mass subset of $PM_{10}$. A positive difference indicates optical sizing drift, high-humidity hygroscopic swelling, or calibration divergence between dual beta-attenuation monitors.
* **Handling:** Retained in Parquet; flagged in audit ledger with parameter `pm25_pm10_inversion`, recording $PM_{2.5}$ value, $PM_{10}$ value, and difference ($\Delta = PM_{2.5} - PM_{10}$).

### Rule D: Defensible Range / Negative Value Violations
* **Definition:** Atmospheric pollutant mass concentrations cannot be negative.
* **Rule:** If $PM_{2.5} < 0$, $PM_{10} < 0$, $NO_2 < 0$, $SO_2 < 0$, $CO < 0$, or $\text{Ozone} < 0$, record an audit event of type `negative_concentration_violation`.

---

## 6. Curated Storage & Output Contract

### 6.1 Storage Format
* High-performance columnar Apache Parquet.
* Compression: `zstd` or `snappy`.
* Engine: DuckDB 2.0.0.

### 6.2 Partitioning Layout
Curated observations are written using Hive-style directory partitioning by `station_id` and `year`:

```text
data/processed/observations/
  station_id=site_5810/
    year=2024/
      part-0.parquet
    year=2025/
      part-0.parquet
  station_id=site_5113/
    year=2024/
      part-0.parquet
    year=2025/
      part-0.parquet
  station_id=site_5413/
    year=2024/
      part-0.parquet
    year=2025/
      part-0.parquet
```

### 6.3 Atomicity & Idempotency
* Writes must target a temporary directory (`data/processed/_staging/`) and atomically move to `data/processed/observations/` only after full validation passes.
* Re-running the pipeline on identical raw source files must produce identical data row counts and deterministic audit records.
