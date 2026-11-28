# Mumbai AirWatch — Pollution Episode Review & Evidence Intelligence

[![Cloudflare Workers](https://img.shields.io/badge/Deployed%20on-Cloudflare%20Workers-f38020?logo=cloudflare&logoColor=white)](https://mumbai-airwatch.meetpokal.workers.dev)
[![Python Test Suite](https://img.shields.io/badge/Python%20Tests-72%2F72%20Passing-16a34a?logo=pytest&logoColor=white)](#7-tests--reproducibility)
[![Frontend Test Suite](https://img.shields.io/badge/Vitest-16%2F16%20Passing-16a34a?logo=vitest&logoColor=white)](#7-tests--reproducibility)
[![E2E QA Suite](https://img.shields.io/badge/Playwright-19%2F19%20Passing-16a34a?logo=playwright&logoColor=white)](#7-tests--reproducibility)
[![Live Edge QA](https://img.shields.io/badge/Edge%20QA-15%2F15%20Passing-16a34a?logo=playwright&logoColor=white)](#7-tests--reproducibility)
[![License: Code](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](DATA_LICENSES.md)

> **Live Public Application:** **[https://mumbai-airwatch.meetpokal.workers.dev](https://mumbai-airwatch.meetpokal.workers.dev)**

**Mumbai AirWatch** is a quality-aware environmental data intelligence and decision-support application built for environmental analysts, sustainability reporting teams, and environmental consultancies. It audits continuous ambient air quality monitoring systems (CAAQMS) across the Mumbai metropolitan basin, couples in-situ ground observations with mesoscale ECMWF ERA5 meteorological reanalysis, isolates sensor anomalies (hardware saturation, flatlines, optical drift), and determines whether candidate pollution episodes withstand rigorous measurement-quality filtering.

---

## 1. Problem: The Fragility of Ordinary AQI Dashboards

Most ambient air quality platforms operate as passive display dashboards: they aggregate real-time telemetry, compute single Air Quality Index (AQI) numbers, and display municipal heatmaps. However, for environmental consultants, corporate ESG reporting teams, and compliance analysts, generic dashboards introduce significant analytical risks:

1. **Unscreened Sensor Reliability Anomalies:** Optical particle counters and beta attenuation monitors experience hardware saturation (e.g., hitting ceiling readings of 1,000 µg/m³), mechanical flatlines, or optical drift. In unvetted aggregations, these anomalies artificially drive multiday episode classifications.
2. **Missing Meteorological Ventilation Context:** High ground-level particulate concentrations are often misattributed exclusively to localized emission spikes when they may actually be driven by mesoscale atmospheric stagnation (shallow boundary layer height and calm surface winds) that traps normal background emissions. Conversely, elevated readings during strong regional ventilation warrant scrutiny for localized plumes or sensor calibration drift.
3. **Black-Box Imputation & Downward Exposure Bias:** Many public reporting pipelines silently backfill missing observations with synthetic interpolation, hiding data gaps and distorting multi-day mean exposure assessments.
4. **Indefensible Audit Trails:** Analysts frequently spend dozens of hours manually downloading raw spreadsheets, checking calibration timestamps, and drafting compliance memos without a reproducible ledger.

**Mumbai AirWatch solves this by providing a traceable, evidence-driven decision-support product that triages candidate pollution episodes, stress-tests them under counterfactual quality scenarios, and exports audit-ready dossiers.**

---

## 2. Target Users & Operational Benefits

- **Environmental Analysts & Consultancies:** Rapidly prioritize which candidate pollution episodes require formal investigation, identify whether sensor artifacts drive exceedance findings, and generate defensible technical reports.
- **Corporate Sustainability & ESG Reporting Teams:** Verify that site-adjacent monitoring data used in annual environmental disclosures are mathematically complete and free of sensor saturation artifacts.
- **Municipal & Regulatory Researchers:** Trace the regional dispersion context of retrospective episodes across 2024–2025 using verified ECMWF ERA5 reanalysis without conflating mesoscale mixing depth with local microclimates.

*(Note: These operational benefits reflect software decision-support capabilities; they do not represent measured public health outcomes, company financial savings, or statutory legal certifications).*

---

## 3. Product Architecture: Six Analytical Review Areas

The application is organized into six purpose-built investigative areas:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Mumbai AirWatch Web UI                             │
├──────────────────┬──────────────────┬──────────────────┬────────────────────┤
│ Area A: Review   │ Area B: Episode  │ Area C: Quality  │ Area D: Regional   │
│ Queue (198 Cases)│ Dossier (15-min) │ Sensitivity      │ Meteorology (ERA5) │
├──────────────────┴──────────────────┴──────────────────┴────────────────────┤
│ Area E: Evidence Export (MD/JSON/CSV) │ Area F: 96-Slot Completeness        │
└───────────────────────────────────────┴─────────────────────────────────────┘
```

### Area A — Review Queue & Triage Table
Sortable, multi-filter ledger of all **198 candidate pollution episodes** assembled from 2024–2025 ground monitoring data across 3 stations.
- **Primary Review Dispositions:**
  - `Elevated concentration across both scenarios` (193 episodes)
  - `Screening result sensitive to flagged measurements` (4 episodes)
  - `Regional stagnation screen not met` (1 episode)
- **Secondary Contextual Flags:**
  - `Met context unavailable in ledger` (61 episodes)
  - `Elevated regional ventilation during episode` (55 episodes)
- **Multi-Dimensional Filtering:** Real-time filtering by Monitoring Station, Pollutant (PM2.5, PM10), Disposition, Duration, Year, and Full-Text Case Search.
- **Interactive Station Map:** Leaflet map detailing CAAQMS ground coordinates and the regional ERA5 grid point.

![Review Queue](reports/phaseB2/screenshots/01_review_queue_desktop.png)

### Area B — Episode Evidence Dossier & 15-Minute Observation Series
High-resolution visual inspection of 15-minute continuous observations across the episode duration.
- **Scenario Comparison:** Synchronized dual-series chart displaying **Scenario A (Raw Baseline)** vs **Scenario B (Quality-Filtered)** alongside the CPCB 24-hr NAAQS reference threshold (PM2.5: 60 µg/m³, PM10: 100 µg/m³).
- **Clean Event Markers:** Flagged sensor anomalies are marked with vertical dashed reference lines, interactive tooltips, and a compact tabular inventory of all flagged intervals.
- **Timeline Zoom Slider:** Intraday brush and zoom controls for micro-level interval inspection.

![Episode Evidence Dossier](reports/phaseB2/screenshots/03_episode_evidence_dossier.png)

### Area C — Quality Sensitivity & Robustness Matrix
Evaluates whether sensor anomalies alter regulatory screening exceedances across the 4 quality-sensitive candidate episodes.
- **Counterfactual Scenario A vs B:** Compares raw observations against quality-filtered subsets where hardware saturation, flatline, or optical drift intervals are excluded.
- **Concentration Delta & Outcome Shifts:** Pinpoints exact concentration shifts (e.g., `-25.57 µg/m³` in episode `EP-site_5413-pm10-20240603-095`) and documents when sensor exclusion causes an exceedance finding to drop below CPCB reference limits.

![Robustness and Sensitivity](reports/phaseB2/screenshots/04_robustness_sensitivity.png)

### Area D — Regional Meteorology & Dispersion Investigation
Couples episode timelines with hourly ECMWF ERA5 mesoscale reanalysis.
- **Atmospheric Mixing Profiles:** Dual-axis time-series visualization tracking Boundary Layer Height (BLH, meters), 10m Surface Wind Speed (m/s), and Ventilation Coefficient ($m^2/s$).
- **Measured Metrics vs Screening Criteria:** Distinct metric cards comparing measured episode minima against diagnostic criteria ($h_{PBL} < 400\text{ m}$ for stagnation, $U_{10} < 2.2\text{ m/s}$ for calm air).
- **Upstream Reanalysis Absence Transparency:** Contextual ledger alerts detailing the exact dates where upstream ERA5 BLH was missing from the Copernicus archive.

![Regional Meteorology](reports/phaseB2/screenshots/05_regional_meteorology.png)

### Area E — Canonical Evidence Export & Audit Dossier
Zero-overhead client-side export generator producing authoritative, pre-compiled review dossiers.
- **Markdown Dossiers (`.md`):** Formal environmental review memos including case metadata, quality scenario comparisons, hourly meteorological summaries, and traceable audit recommendations.
- **Partitioned JSON (`.json`):** Strict Schema v1.0.0 evidence packages containing all underlying 15-minute series, reanalysis values, and sensor event flags for automated ingestion into enterprise ESG pipelines.
- **Review Queue CSV (`.csv`):** Tabular export of filtered episodes for spreadsheet analysis.

### Area F — Daily Completeness & Intraday Sampling Inspector
Audits the temporal resolution of ground telemetry across all 731 calendar days.
- **96-Slot Intraday Barcode Ribbon:** Visualizes every 15-minute sampling interval (00:00 to 23:45 IST) as a color-coded bar (teal = valid reading, rose = unrecorded/null).
- **Screening Rule:** Enforces the project-defined requirement of at least 72 valid readings (75%) per station-day to qualify for multi-day episode assembly.
- **Statutory Non-Equivalence Notice:** Explicitly distinguishes data-engineering completeness screening from formal CPCB regulatory compliance certification.

![Daily Completeness Inspector](reports/phaseB2/screenshots/07_daily_completeness_inspector.png)

---

## 4. Ingestion & Analytical Methodology

### Ground Monitoring Data
- **Spatial Scope:** Three Continuous Ambient Air Quality Monitoring Stations (CAAQMS) operated under the Maharashtra Pollution Control Board (MPCB):
  1. **Bandra Kurla Complex (BKC)** (`site_5810`): Commercial / high-density traffic corridor.
  2. **Borivali East** (`site_5113`): Suburban residential / Sanjay Gandhi National Park boundary.
  3. **Mulund West** (`site_5413`): Mixed urban / industrial edge.
- **Temporal Scope:** 731 calendar days covering **January 1, 2024 to December 31, 2025** (Leap Year).
- **Sampling Volume & Nominal Slots:** **210,528 source records across three monitoring stations, covering January 1, 2024 to December 31, 2025, at a nominal 15-minute sampling interval** ($96\text{ slots/day} \times 731\text{ days} = 70,176\text{ scheduled records/station}$).
  > *Note on Data Accounting:* The 210,528 nominal source records include unrecorded intervals and missing readings; they are not all valid observations. Valid observation counts, sensor quality flags, and quarantined station-days (**442 station-days** with $<72$ valid slots) are conceptually and mathematically distinct.

### Data Quality Assurance & Zero-Imputation Contract
- **Zero Imputation:** Missing observations are strictly preserved as true `null` values (`base: null, filt: null`). No synthetic linear interpolation, mean substitution, or autoregressive forward-filling is applied.
- **75% Daily Completeness Screen:** A station-day must contain at least 72 valid 15-minute observations ($\ge 75\%$) to be eligible for multi-day episode assembly. Station-days failing this threshold (**442 station-days** across the corpus) are quarantined to prevent downward exposure bias.
- **Multi-Day Episode Assembly:** Candidate episodes require an elevated daily mean exceeding CPCB 24-hr NAAQS reference levels for at least **2 consecutive complete calendar days**.
- **Sensor Reliability Screening:** Flagged sensor intervals include:
  - Hardware ceiling saturation (e.g. readings at instrument maximum limit of 1,000 µg/m³).
  - Unphysical flatlines ($\ge 4$ consecutive identical floating-point values during non-zero periods).
  - Rapid optical baseline drift.

### Meteorological Context & ERA5 Reanalysis
- **Atmospheric Model:** Hourly single-level atmospheric reanalysis from ECMWF ERA5 (via the Copernicus Climate Data Store / Open-Meteo Historical Archive).
- **Grid Footprint:** $0.25^\circ \times 0.25^\circ$ grid cell (~$28\text{ km} \times 31\text{ km}$ at Mumbai's latitude), centered at $19.086115^\circ\text{ N}, 72.852910^\circ\text{ E}$ (elevation 6.0 m).
- **Diagnostic Stagnation Screen:**
  - Boundary Layer Height: $h_{PBL} < 400\text{ m}$ (indicating reduced vertical mixing volume).
  - Surface Wind Speed: $U_{10} < 2.2\text{ m/s}$ (indicating calm regional horizontal ventilation).
- **Ventilation Coefficient:** Computed as the hourly mean of $(h_{PBL} \times U_{10})$ products across the episode window ($m^2/s$).

---

## 5. Verified Analytical Findings

From the 210,528 nominal scheduled ground records across 2024–2025, the analytical engine assembled and triaged **198 candidate pollution episodes**:

### Primary Mutually Exclusive Triage Dispositions (Sum = 198)

| Primary Disposition | Count | Percentage | Analytical Meaning |
|---|---|---|---|
| **Elevated across both scenarios** | **193** | **97.5%** | Exceedance finding remains elevated under both tested scenarios when flagged intervals are excluded |
| **Sensitive to flagged measurements** | **4** | **2.0%** | Mean concentrations adjust upon excluding sensor anomalies (1 shifts below reference limit) |
| **Regional stagnation screen not met** | **1** | **0.5%** | `EP-site_5413-pm10-20240707-097`: elevated PM10 persisted despite deep mixing ($h_{PBL} = 688.8\text{ m}$) and brisk winds ($U_{10} = 4.37\text{ m/s}$) |
| **Total Candidate Episodes** | **198** | **100.0%** | Complete triaged episode corpus across all three monitoring stations |

### Secondary Contextual & Quality Indicators (Non-Exclusive)

| Secondary Indicator | Count | Context / Root Cause |
|---|---|---|
| **Screening Outcome Shift** | **1** | Subset of the 4 sensitive cases: `EP-site_5413-pm10-20240603-095` drops single-day mean below the 100 µg/m³ limit upon excluding 8 saturation readings |
| **Regional Low Dispersion Flag** | **55** | Met regional stagnation criteria ($h_{PBL} < 400\text{ m}$ and $U_{10} < 2.2\text{ m/s}$) |
| **Meteorology Unavailable in Ledger** | **61** | Traced to 181 calendar dates where ERA5 BLH was missing upstream in Copernicus archive |
| **Quarantined Station-Days** | **442** | Station-days excluded from episode assembly due to failing the $<72$ slot completeness screen |

---

## 6. Technical Stack & Architecture

### Backend & Analytical Engine
- **Language / Runtime:** Python 3.11+ minimum supported (`requires-python = ">=3.11"` in `pyproject.toml`); verified on Python 3.14.8.
- **Analytical Database:** DuckDB 1.x (columnar in-process SQL engine executing zero-copy arrow pipelines)
- **DataFrames:** Polars & Apache Arrow
- **Static Export Pipeline:** `tools/export_static_json.py` partitions analytical results into schema-validated JSON files (`frontend/public/data/`).

### Frontend & Public Delivery
- **Framework:** React 18 with TypeScript 5
- **Build Tool:** Vite 5 with Rollup code-splitting
- **Styling:** Tailwind CSS 3
- **Visualization:** Apache ECharts 5 (dynamic lazy loading on chart routes)
- **Geospatial Mapping:** Leaflet 1.9 (lazy-loaded upon user toggle)
- **Routing:** React Router 6 in SPA Mode
- **Edge Hosting:** Cloudflare Workers Static Assets (Zero-Hosting-Cost Free Tier)

---

## 7. Tests & Reproducibility

The repository maintains automated test suites spanning unit, analytical, integration, navigation, and live-URL browser QA:

| Test Suite | Environment | Scope | Passing Tests | Audit Reference |
|---|---|---|---|---|
| **Python Test Suite** | `pytest` (Python 3.14.8) | Ingestion, data contracts, DuckDB aggregations, meteorology pairing, export serialization | **72 / 72** | Phase 5.1 / Phase C / E1.1 |
| **Frontend Test Suite** | `vitest` (Node.js 20) | Route mounting, review queue filtering, sensitivity matrix, barcode rendering, error recovery | **16 / 16** | Phase B2 (12) + Phase C additions (4) in `RobustnessView.test.tsx` |
| **Automated QA Suite** | Playwright (Preview) | 19 end-to-end integration tests (deep linking, downloads, search, mobile drawer) | **19 / 19** | Phase C / `tools/qa_navigation_test.py` |
| **Public Deployment QA** | Playwright (Live Edge) | 15 live HTTPS tests against `mumbai-airwatch.meetpokal.workers.dev` | **15 / 15** | Phase D / `tools/verify_public_deployment.py` |
| **Static Asset Hygiene** | Custom scanner | Scanned 410 static files for secrets, tokens, Windows host paths, and local file URIs | **0 leaks** | Phase C / `tools/qa_hygiene_check.py` |

---

## 8. Local Installation & Execution Guide

### Prerequisites
- Python 3.11+ (verified on Python 3.14.8)
- Node.js 18+ (Node.js 20 recommended) and npm

### 1. Clone & Set Up Python Environment
```bash
git clone https://github.com/meetpokal/MumbaiAirWatch.git
cd MumbaiAirWatch

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate    # On Linux/macOS
# or .\.venv\Scripts\activate # On Windows

# Install Python analytical dependencies
pip install -r requirements.txt
```

### 2. Run Python Analytical Tests & Static JSON Export
```bash
# Execute analytical test suite
pytest

# Regenerate static JSON data exports into frontend/public/data/
python tools/export_static_json.py
```

### 3. Set Up & Run Frontend
```bash
cd frontend

# Install dependencies
npm ci

# Run Vitest test suite
npm test

# Start local development server
npm run dev
# -> Opens http://localhost:5173
```

### 4. Build & Preview Production Bundle
```bash
# Compile production bundle with TypeScript validation
npm run build

# Preview production build locally via Vite preview
npm run preview
# -> Serves http://localhost:4173

# Or test with local Cloudflare Wrangler emulator
npm run cf:dev
# -> Serves http://localhost:8787
```

### 5. Deploy to Cloudflare Workers Static Assets
```bash
# Verify dry-run
npm run cf:dry-run

# Deploy to Cloudflare Workers
npm run deploy
```

---

## 9. Important Scientific & Regulatory Boundaries

To ensure defensible environmental analysis, Mumbai AirWatch explicitly documents the following scientific limitations:

1. **Screening Reference vs Statutory Violations:** Ground concentrations are evaluated against published CPCB 24-hr NAAQS reference levels ($60\ \mu\text{g/m}^3$ for PM2.5, $100\ \mu\text{g/m}^3$ for PM10) for retrospective triage. Passing or failing this screen must never be interpreted or labeled as official statutory legal certification.
2. **Boundary Layer Height vs Temperature Inversions:** Low ERA5 boundary layer height ($<400\text{ m}$) correlates with atmospheric trapping potential and shallow vertical mixing volume. It **does not confirm a temperature inversion ($dT/dz > 0$)**, which would require vertical atmospheric radiosonde soundings. **No radiosonde soundings were acquired or analyzed in this project.**
3. **Mesoscale Reanalysis vs Local Turbulence:** ECMWF ERA5 operates on a ~$31\text{ km}$ regional grid cell. Because all three Mumbai CAAQMS monitoring stations are separated by 11–18 km, they share a single regional ERA5 grid cell. Reanalysis does not resolve street-canyon turbulence, building downwash, or microclimatic sea-breeze fronts.
4. **Non-Causal Regional Stagnation:** Identifying regional atmospheric stagnation explains why ambient concentrations remained trapped; it does not identify specific emission sources or prove that local emitters increased activity.
5. **Sensor Saturation Exclusions:** Excluding sensor saturation readings under Scenario B reveals statistical sensitivity. The true ambient concentration during saturated intervals remains unresolved without independent co-located physical monitoring.

---

## 10. Licensing & Data Provenance

Complete details are documented in [DATA_LICENSES.md](DATA_LICENSES.md):

- **Software Code:** Open source under the [MIT License](DATA_LICENSES.md#1-project-software-code).
- **Ground Monitoring Telemetry:** Sourced from Central Pollution Control Board (CPCB) and Maharashtra Pollution Control Board (MPCB) via the [OpenCity India Urban Data Portal](https://data.opencity.in/dataset/mumbai-hourly-air-quality-reports) (*Mumbai Hourly Air Quality Reports*, ID `a99667bf-a5b8-40ae-9553-1329847292f4`), published under **Other (Public Domain) [`other-pd`]**.
- **Meteorological Reanalysis:** ECMWF ERA5 reanalysis courtesy of the Copernicus Climate Change Service (C3S) / Open-Meteo Historical Weather API, licensed under the **Copernicus Open Access Licence / CC-BY 4.0**.
  > *Data Attribution: Atmospheric reanalysis parameters derived from Copernicus ERA5 datasets via Open-Meteo Historical Archive API.
