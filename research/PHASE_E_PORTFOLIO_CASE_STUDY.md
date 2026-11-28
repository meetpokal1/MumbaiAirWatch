# Portfolio Case Study: Mumbai AirWatch

**Domain:** Environmental Data Engineering & Decision-Support Systems  
**Live Public Product:** [https://mumbai-airwatch.meetpokal.workers.dev](https://mumbai-airwatch.meetpokal.workers.dev)  
**Target Audience:** Environmental consultancies, ESG audit teams, sustainability reporting analysts  

---

## 1. Problem: The Operational Risk of Unscreened Environmental Data

Environmental consultants and ESG analysts responsible for corporate emissions reporting or compliance assessments face a recurring operational obstacle: public air monitoring telemetry is often ingested directly from government dashboards without data-quality validation.

In continuous ambient air quality monitoring systems (CAAQMS):
- **Sensor Hardware Anomalies:** Optical and beta attenuation instruments can experience hardware saturation (sticking at 1,000 µg/m³), mechanical flatlines, or optical drift. In standard unweighted aggregations, these instrument failures produce false multiday pollution episodes.
- **Conflation with Atmospheric Stagnation:** Without regional meteorological dispersion context, analysts cannot distinguish whether elevated concentrations reflect localized facility plumes or mesoscale boundary layer stagnation trapping background emissions.
- **Silent Imputation:** Common reporting pipelines silently backfill missing sensor intervals with linear interpolation, creating hidden exposure biases.
- **Manual Overhead:** Analysts spend dozens of hours cross-referencing raw CSV files, station logs, and reanalysis data without an integrated, traceable audit trail.

---

## 2. Solution: Evidence-Driven Decision Support

Mumbai AirWatch evaluates **210,528 source records across three monitoring stations, covering January 1, 2024 to December 31, 2025, at a nominal 15-minute sampling interval** ($96\text{ slots/day} \times 731\text{ days} = 70,176\text{ scheduled records/station}$). Coupled with hourly ECMWF ERA5 reanalysis, the platform provides defensible analytical intelligence.

Rather than acting as a generic AQI viewer, the application functions as an audit ledger:
1. **Assembles Candidate Episodes:** Identifies continuous multiday periods exceeding reference thresholds (CPCB 24-hr NAAQS: 60 µg/m³ PM2.5, 100 µg/m³ PM10) using a strict 75% daily completeness filter.
2. **Counterfactual Quality Scenarios:** Evaluates whether findings withstand sensor screening by comparing Scenario A (raw baseline) against Scenario B (quality-filtered without saturation, flatlines, or optical drift).
3. **Coupled Meteorological Stagnation Screening:** Pairs every episode with hourly ERA5 boundary layer height (BLH) and 10m wind speed to identify mesoscale ventilation constraints ($h_{PBL} < 400\text{ m}$, $U_{10} < 2.2\text{ m/s}$).
4. **Traceable Evidence Exports:** Generates audit-ready Markdown dossiers and schema-validated JSON packages for direct export into compliance reports.

---

## 3. Data & Methodology

### Ground Telemetry
- **Stations:** Bandra Kurla Complex (BKC, site_5810), Borivali East (site_5113), Mulund West (site_5413).
- **Nominal Scope:** 210,528 nominal 15-minute source records across 731 calendar days (2024–2025).
- **Zero-Imputation Contract:** Missing observations are strictly preserved as true nulls. Station-days with fewer than 72 valid intervals (< 75%) are quarantined (**442 station-days** excluded across the corpus) to prevent downward exposure bias.
- **Data Accounting Distinction:** Scheduled nominal records, valid observations, quality-flagged readings, and quarantined station-days remain conceptually and mathematically distinct.

### Mesoscale Reanalysis
- **Dataset:** ECMWF ERA5 Single-Level Reanalysis ($0.25^\circ \times 0.25^\circ$, ~31 km grid cell).
- **Ventilation Metric:** Computed as the hourly mean of $(h_{PBL} \times U_{10})$ products across the episode window ($m^2/s$).
- **Evidence Boundary:** The mesoscale reanalysis resolves regional mixing volume across the air basin; it does not resolve localized street-canyon turbulence or individual source plumes. Low BLH indicates atmospheric trapping volume, not a radiosonde-confirmed temperature inversion. **No radiosonde soundings were acquired or analyzed.**

---

## 4. Key Empirical Findings

From the 210,528 nominal source records, the engine assembled and evaluated **198 candidate pollution episodes**:

### Primary Mutually Exclusive Triage Dispositions (Sum = 198)

| Finding Category | Count | Percentage | Analytical Meaning |
|---|---|---|---|
| **Robust Across Both Scenarios** | **193** | **97.5%** | Concentrations remained elevated above reference levels even when sensor anomalies were excluded |
| **Quality-Sensitive Episodes** | **4** | **2.0%** | Overlap documented sensor saturation or flatline events |
| **Regional Stagnation Screen Not Met** | **1** | **0.5%** | `EP-site_5413-pm10-20240707-097`: elevated PM10 persisted under active ventilation ($h_{PBL} = 688.8\text{ m}$, $U_{10} = 4.37\text{ m/s}$) |
| **Total Candidate Episodes** | **198** | **100.0%** | Full triaged episode corpus |

### Secondary Contextual & Quality Indicators (Non-Exclusive)

| Secondary Indicator | Count | Analytical Meaning |
|---|---|---|
| **Exceedance Classification Shift** | **1** | Subset of the 4 sensitive cases: `EP-site_5413-pm10-20240603-095` drops single-day mean below the 100 µg/m³ limit upon excluding 8 saturation readings |
| **Low Dispersion (Stagnation) Flag** | **55** | Met regional stagnation criteria ($h_{PBL} < 400\text{ m}$ and $U_{10} < 2.2\text{ m/s}$) |
| **Meteorology Unavailable in Ledger** | **61** | Traced to 181 calendar dates where ERA5 BLH was missing upstream in Copernicus archive |
| **Quarantined Station-Days** | **442** | Station-days failing the $<72$ slot completeness screen |

---

## 5. System Architecture & Performance

### Analytical Engine (Local Python / DuckDB)
- In-process SQL queries with zero-copy Apache Arrow / Polars transformations.
- Python 3.11+ minimum supported (`requires-python = ">=3.11"`); verified on Python 3.14.8.
- Automated static export pipeline (`tools/export_static_json.py`) partitioning analytical datasets into schema-validated JSON.

### Public Web Application (Cloudflare Edge)
- Single Page Application built with React 18, TypeScript 5, Vite 5, and Tailwind CSS.
- Interactive visualizations via Apache ECharts 5 (lazy-loaded on observation series).
- Geospatial site mapping via Leaflet 1.9 (lazy-loaded).
- Global edge delivery on Cloudflare Workers Static Assets with SPA fallback.
- **Initial transfer footprint:** ~84.0 KB gzipped. Zero hosting costs.

---

## 6. Technical Evidence & Test Suite

The system enforces automated validation across four independent layers:
- **72 Python unit/integration tests (`pytest`)**: Ingestion contracts, DuckDB aggregations, meteorological pairing, static JSON serialization.
- **16 Frontend unit tests (`vitest`)**: Route mounting, review queue filtering, sensitivity matrix, barcode rendering, error recovery (12 from Phase B2 + 4 added in Phase C for `RobustnessView.test.tsx`).
- **19 Playwright preview tests**: End-to-end user navigation, search, filters, download generation, mobile drawer.
- **15 Playwright edge verification tests**: Live HTTPS tests on `https://mumbai-airwatch.meetpokal.workers.dev` confirming 0 console errors and 0 broken network assets.

---

## 7. Demonstrated Value vs Boundaries

- **Demonstrated:** Prioritizes questionable pollution findings, quantifies statistical sensitivity to sensor anomalies, couples regional ventilation context, and generates reproducible audit dossiers.
- **Not Claimed:** Does not claim measured corporate financial savings, causal source attribution, public health outcomes, or statutory regulatory certifications. Exceedance comparisons evaluate reference levels against CPCB NAAQS, not legal adjudications.
