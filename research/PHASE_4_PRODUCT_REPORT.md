# Mumbai AirWatch — Phase 4: Evidence-Driven Decision-Support Product Report

**System Name:** Mumbai AirWatch — Pollution Episode Review & Evidence Intelligence  
**Phase:** Phase 4 Engineering & Phase 4.1 Release-Integrity Audit  
**Date:** October 2026  
**Audience:** Environmental Data Analysts, Regulatory Audit Teams, Sustainability Reporting Consultants  
**Coverage Scope:** 3 CAAQMS Ground Stations across Mumbai Metropolitan Region (BKC `site_5810`, Borivali East `site_5113`, Mulund West `site_5413`), continuous 15-minute observations (210,528 records across 2024–2025).

---

## 1. Executive Summary & Operational Mission

Traditional ambient air quality monitoring workflows suffer from two opposite failure modes:
1. **Uncritical Exceedance Reporting:** Generic AQI dashboards treat every raw sensor spike as a verified pollution violation, generating false alarms from hardware saturation (e.g. $1000\ \mu\text{g/m}^3$ optical sensor clipping) or sensor flatlines.
2. **Expensive, Manual Verification Bottlenecks:** Environmental analysts and consulting teams spend hours per episode manually downloading CSVs, aligning timestamps, looking up weather data, and checking instrument health logs to justify or discard candidate episodes.

**Mumbai AirWatch Phase 4 & 4.1** delivers an operational, reproducible decision-support application (`streamlit_app.py`, `src/app/`) that transforms the verified Phase 1 ingestion, Phase 2 quality-aware statistical engine, and Phase 3 meteorological context analysis into an automated **Episode Review & Evidence Intelligence Product**.

### Verified Operational Capabilities
- **Automated Evidence Assembly:** Instantly loads 15-minute raw observation time series, overlays sensor-reliability events, computes quality sensitivity deltas ($\Delta \mu$), and pairs regional atmospheric dispersion metrics (mixing depth and ventilation).
- **Two-Dimensional Review Framework:** Decouples the primary review disposition (robustness to data quality) from non-exclusive secondary evidence flags (meteorological indicators and event overlaps).
- **Decision Traceability:** One-click generation of standalone **Case Evidence Dossiers** in Markdown and HTML with complete cryptographic provenance, mathematical definitions, and scientific boundary caveats.

---

## 2. Product Architecture & Component Design

The application architecture enforces strict data-contract integrity and zero data-loss:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Streamlit Application                           │
│                          (streamlit_app.py)                            │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
           ┌────────────────────────┴────────────────────────┐
           ▼                                                 ▼
┌──────────────────────────────────────┐  ┌──────────────────────────────┐
│       src/app/data_service.py        │  │       src/app/export.py      │
│  - DuckDB 1.x zero-imputation query  │  │  - Markdown Dossier Engine   │
│  - Parquet partition filtering       │  │  - Standalone HTML Generator │
│  - Sensitivity delta calculation     │  │  - Cryptographic Provenance  │
└──────────────────┬───────────────────┘  └──────────────────────────────┘
                   │
    ┌──────────────┴──────────────────────────┐
    ▼                                         ▼
┌────────────────────────────────┐  ┌──────────────────────────────────┐
│  Canonical Observations        │  │  Meteorological Context Cache    │
│  data/processed/observations/  │  │  data/processed/meteorology/     │
│  (Hive: station_id/year/)      │  │  (ECMWF ERA5 ~31km Hourly)       │
└────────────────────────────────┘  └──────────────────────────────────┘
```

### Module Breakdown
1. **`src/app/data_service.py`**:
   - High-performance DuckDB query interface directly scanning partitioned Parquet files (`data/processed/observations/*/*/*.parquet`).
   - Implements dynamic zero-imputation masking: joins observation timestamps against `data/processed/quality/sensor_reliability_events.csv`, masking flagged saturation/flatline intervals to `NULL` in Scenario B without altering canonical storage.
   - Computes episode-level robustness metrics: baseline mean ($\mu_A$), filtered mean ($\mu_B$), mean shift ($\Delta \mu = \mu_B - \mu_A$), excluded interval count, and screening shifts.
2. **`src/app/export.py`**:
   - Produces self-contained, publication-grade Case Evidence Dossiers in Markdown (`.md`) and HTML (`.html`).
   - Embeds complete station metadata, CPCB 24-hr screening thresholds, scenario comparison tables, overlapping sensor reliability audit trails, ECMWF ERA5 dispersion parameters, and mandatory scientific caveats.
3. **`streamlit_app.py`**:
   - Interactive, five-area operational review interface designed for analyst efficiency.

---

## 3. Two-Dimensional Review Framework & Triage Rules

To eliminate classification ambiguity, the product strictly separates **Primary Review Dispositions** (mutually exclusive outcome determinations) from **Secondary Evidence / Context Flags** (non-exclusive contextual indicators).

### A. Primary Review Disposition (Mutually Exclusive Partition)
Every eligible candidate episode receives exactly one primary disposition:

| Primary Review Disposition | Empirical Condition & Precedence | Episodes (N) | Share (%) | Analyst Action / Determination |
|---|---|---|---|---|
| **`Reference-level finding remains elevated under both tested scenarios`** | Baseline mean $\mu_A > \text{Ref}$ AND Filtered mean $\mu_B > \text{Ref}$; zero overlapping sensor-reliability events. | **193** | 97.47% | The daily mean remains above the reference under both tested scenarios. Confirm measurement validity, coverage and applicable assessment requirements before drawing a formal regulatory conclusion. |
| **`Screening result sensitive to flagged measurements`** | Overlaps one or more hardware saturation ($\ge 1000\ \mu\text{g/m}^3$) or flatline candidate events; exclusion alters screening outcome, mean ($\Delta \mu \ne 0$), or contracts episode duration. | **4** | 2.02% | Evaluate under Scenario B. Exclude flagged saturation/flatline intervals and verify with secondary monitoring or physical maintenance logs before drawing conclusions. |
| **`Further investigation required (anomalous dispersion)`** | Elevated pollutant concentrations ($\mu > \text{Ref}$) occur where regional conditions do not meet the configured stagnation screen ($h_{PBL} > 600$ m, $U_{10} > 3.5$ m/s, $V_c > 2000\ \text{m}^2/\text{s}$). | **1** | 0.51% | High investigation priority: follow up on potential localized emission sources, site activity, or unflagged optical calibration drift; regional meteorology does not indicate stagnant accumulation. |
| **`Insufficient evidence or coverage`** | Daily observation completeness $< 75\%$ ($< 72$ valid intervals of 96). | **0** | 0.00% | Quarantined under zero-imputation contract. Excluded from regulatory screening to prevent sampling bias. (Evaluated on the daily observation level; 442 station-days quarantined). |
| **Total Eligible Candidates** | **Mutually exclusive sum** | **198** | **100.00%** | **Full ledger reconciliation verified.** |

### B. Secondary Evidence / Context Flags (Non-Exclusive)
In addition to its primary disposition, each episode is tagged with independent evidence flags:

| Secondary Evidence Flag | Empirical Condition | Matching Episodes | Purpose |
|---|---|---|---|
| **`regional_low_dispersion_flag`** | ERA5 $h_{PBL} < 400$ m and $U_{10} < 2.2$ m/s (`STAGNANT_ATMOSPHERE`) | **55** | Flags coincidence with regional indicators consistent with reduced dispersion. |
| **`regional_stagnation_not_met_flag`** | ERA5 $h_{PBL} > 600$ m and $U_{10} > 3.5$ m/s (`VENTILATED_ATMOSPHERE`) | **1** | Flags episodes where regional atmospheric ventilation is brisk. |
| **`candidate_overlaps_quality_event_flag`** | Episode window overlaps a documented saturation or flatline event | **4** | Alerts analysts to instrument reliability flags. |
| **`screening_outcome_changes_flag`** | Daily screening status changes or episode bounds contract in Scenario B | **4** | Highlights cases where data quality alters episode duration or exceedance status. |
| **`meteorological_data_available_flag`** | Hourly ECMWF ERA5 BLH and ventilation parameters available | **137** | Verifies regional meteorological reanalysis coverage. |
| **`meteorological_data_unavailable_flag`** | Hourly ECMWF ERA5 BLH unindexed in source API | **61** | Documents periods where regional dispersion data is unavailable without imputation. |
| **`daily_completeness_screen_passed`** | Day meets $\ge 75\%$ valid observations contract | **198** | Confirms 100% of candidate episodes satisfy data completeness rules. |

---

## 4. Empirical Case Highlights

### Case 1: The June 2024 Mulund West Saturation Case
- **Episode ID:** `EP-site_5413-pm10-20240603-095` (Mulund West PM10)
- **Initial Baseline Finding (Scenario A):** 3-day continuous PM10 exceedance episode (2024-06-03 to 2024-06-05) with peak reading of $288.95\ \mu\text{g/m}^3$ and episode mean of $179.85\ \mu\text{g/m}^3$.
- **Automated Sensor Audit:** Detected 8 overlapping hardware saturation candidates ($1000\ \mu\text{g/m}^3$ optical sensor ceiling clipping).
- **Sensitivity Recalculation (Scenario B):**
  - **The PM10 screening classification for June 3 changes when two saturation-candidate readings are excluded. This demonstrates sensitivity to those measurements; the true concentration remains unresolved without independent measurement evidence.**
  - On **2024-06-03**, removing 2 saturation spikes dropped the daily mean from $113.73\ \mu\text{g/m}^3$ to $92.87\ \mu\text{g/m}^3$ (**below the CPCB 24-hr reference standard of $100\ \mu\text{g/m}^3$**).
  - On **2024-06-04**, removing 6 saturation spikes dropped the daily mean from $288.95\ \mu\text{g/m}^3$ to $238.76\ \mu\text{g/m}^3$ ($\Delta \mu = -50.19\ \mu\text{g/m}^3$).
  - **Outcome:** The candidate episode contracted from 3 days to 2 days (June 4–5). The classification sensitivity demonstrates that uncritical baseline screening produces misleading duration runs.

### Case 2: The July 2024 Anomalous Dispersion Spike
- **Episode ID:** `EP-site_5413-pm10-20240707-097` (Mulund West PM10, 2024-07-07)
- **Observed Mean:** $124.10\ \mu\text{g/m}^3$ (exceeding $100\ \mu\text{g/m}^3$ reference level).
- **Meteorological Context:** Deep convective boundary layer height ($h_{PBL} = 688.8$ m) and brisk winds ($U_{10} = 4.37$ m/s), yielding a high ventilation coefficient ($V_c = 3062.8\ \text{m}^2/\text{s}$).
- **Outcome:** Triaged into `Further investigation required (anomalous dispersion)`. The case does not meet the configured regional stagnation screen; the system directs analysts to investigate potential localized emission sources or unflagged sensor calibration drift.

---

## 5. User Interface Areas & Runtime Evidence

The application is structured into five cohesive functional areas:

1. **Area A — Review Queue (`tab_queue`):**
   - Sortable table displaying all 198 candidate episodes.
   - Independent filters for Primary Review Disposition, Secondary Context Flags, Station, Pollutant, Year, and Duration.
   - One-click CSV export of the active queue.
   - Context-aware dropdown to select episodes for dossier inspection.
2. **Area B — Episode Evidence Dossier (`tab_dossier`):**
   - Executive KPI cards (Station, Window, Peak, Mean, Primary Disposition, Dispersion State).
   - High-resolution interactive Plotly time series graphing raw observations (grey), quality-filtered observations (blue), CPCB 24-hr reference threshold (red dashed line), and hardware saturation/flatline candidates (red 'x' markers).
   - Overlapping Sensor Reliability Events Audit Trail table.
3. **Area C — Robustness & Sensitivity (`tab_sensitivity`):**
   - Scenario A vs Scenario B comparison matrix.
   - Mean shift ($\Delta \mu$), count and percentage of excluded observations.
   - Neutral sensitivity findings.
4. **Area D — Regional Meteorology Context (`tab_met`):**
   - Dual-axis time series of ECMWF ERA5 boundary layer height (m) and 10m wind speed (m/s).
   - Summary table of episode mixing depth, ventilation coefficient, temperature, and relative humidity.
   - Prominent callout box detailing scientific caveats.
5. **Area E — Evidence Export (`tab_export`):**
   - Dedicated buttons to download the dossier in Markdown (`.md`) and standalone HTML (`.html`).
   - Live rendered Markdown preview.
6. **Area F — Daily Completeness Inspector (`tab_completeness`):**
   - Diagnostic tool verifying the 75% daily completeness contract ($\ge 72$ valid intervals of 96) for any station-date combination.

### Runtime Visual Verification
Genuine runtime screenshots captured via headless browser automation:
- `reports/phase4/screenshots/01_review_queue.png` (Review queue, filters, and KPI banner).
- `reports/phase4/screenshots/02_quality_sensitive_dossier.png` (Mulund West June 2024 saturation case with 15-min series).
- `reports/phase4/screenshots/03_robustness_sensitivity_view.png` (Robustness matrix and Scenario A vs B deltas).
- `reports/phase4/screenshots/04_meteorological_context_view.png` (ERA5 BLH & ventilation profile with caveats).
- `reports/phase4/screenshots/05_exported_evidence_dossier.png` (Export buttons and rendered dossier).

---

## 6. Scientific Integrity & Legal Neutrality Boundaries

1. **Zero-Imputation Contract:** Missing 15-minute sensor readings are never filled using artificial interpolation, forward-filling, or synthetic estimates.
2. **Project Screening vs Legal Compliance:** All evaluations are designated as *project-defined daily reference-level screening* against CPCB standards. The software does not declare official legal non-compliance or statutory violations. Standard determination: *"The daily mean remains above the reference under both tested scenarios. Confirm measurement validity, coverage and applicable assessment requirements before drawing a formal regulatory conclusion."*
3. **Precautionary Sensitivity Interpretation:** An episode where the filtered mean drops below reference is labeled as *sensitive to flagged measurements*, never as a *proven false exceedance*. Measurements reaching a hardware cap can be censored at the device limit; this is not proof that the true ambient concentration was lower.
4. **Mesoscale Reanalysis Scale Caveat:** ECMWF ERA5 data (~31 km grid cell) reflects regional air-basin atmospheric dispersion across Mumbai. The stations are 11–18 km apart and share regional dispersion values. The product explicitly disclaims localized microclimate or street canyon resolution and does not present ERA5 values as independent local station weather measurements.
5. **Atmospheric Stagnation vs Inversion Soundings:** Low boundary layer height ($h_{PBL} < 400$ m) is characterized as *shallow mixing depth / atmospheric stagnation*, never as a *temperature inversion*, which requires vertical atmospheric radiosonde soundings ($dT/dz > 0$).
6. **Inconclusive Confidence Intervals:** Differences whose 95% bootstrap confidence intervals include zero are strictly designated as inconclusive differences, not established non-zero effects.
7. **Empirical Operational Metrics:** Execution metrics describe reproducible rule coverage (100% of candidate episodes triaged), avoiding unsubstantiated manual time or financial savings claims.

---

## 7. Verification & Regression Test Suite

A comprehensive 58-test regression suite covers every phase of the project:

```
tests/test_loader.py       16 passed   (Canonical streaming ingestion, SHA-256 checks, Hive Parquet partitions)
tests/test_analysis.py     16 passed   (Completeness thresholds, aggregation, sensitivity views, diurnal profiling)
tests/test_meteorology.py  14 passed   (ERA5 acquisition, station weather audit, block-bootstraps, CI neutrality)
tests/test_product.py      12 passed   (Product data service, two-dimensional triage, dossier export, neutrality)
-----------------------------------------------------------------------------------------------------------------
TOTAL                      58 passed, 0 failed (100% passing rate in 12.9s)
```
