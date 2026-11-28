# Mumbai AirWatch — Phase E1: GitHub & Portfolio Release Preparation Report

**Date:** November 28, 2026  
**Auditor:** Systems & Release Architecture Specialist  
**Workspace:** `MumbaiAirWatch` (repository root)
**Target Public Repository:** `MumbaiAirWatch`  
**Live Application URL:** `https://mumbai-airwatch.meetpokal.workers.dev`  
**Release Verdict:** **READY FOR GITHUB REPOSITORY INITIALIZATION AND PORTFOLIO PUBLICATION**

---

## 1. Executive Summary

Phase E1 completed the pre-release packaging, repository structure curation, hygiene auditing, README drafting, and portfolio case-study preparation for the **Mumbai AirWatch** public web application and analytical codebase.

All static assets, source code, research documents, and tests were audited to guarantee clean reproducibility, zero secret exposures, zero local path dependencies, and complete separation between software code licensing and third-party open government data licensing.

---

## 2. Recommended Repository Structure

A clean, modular repository structure is prepared to ensure anyone cloning the repository can immediately run tests, execute the analytical pipeline, and build the frontend:

```text
MumbaiAirWatch/
├── .gitignore                      # Python, Node, Wrangler, and temporary build exclusions
├── README.md                       # Comprehensive recruiter- and technical-facing guide
├── pyproject.toml                  # Python package and pytest build configuration
├── requirements.txt                # Python analytical dependencies (DuckDB, Polars, PyArrow, etc.)
├── streamlit_app.py                # Standalone internal analyst review tool
│
├── data/                           # Canonical analytical datasets & raw telemetry
│   ├── raw/
│   │   └── source_probe/           # Raw 15-min CAAQMS CSV files (3 stations, 2024–2025)
│   └── processed/
│       ├── observations/           # Partitioned parquet datasets (site_5113, 5413, 5810)
│       ├── meteorology/            # Canonical hourly ERA5 reanalysis parquet
│       └── quality/                # Sensor reliability events & summary CSVs
│
├── src/                            # Python analytical & ingestion modules
│   ├── ingestion/                  # CSV parser, validation contracts, DuckDB ingestion
│   ├── analysis/                   # Completeness, episodes, meteorology, quality sensitivity
│   └── app/                        # Data service and evidence dossier export logic
│
├── frontend/                       # Public React / TypeScript / Vite application
│   ├── package.json                # Frontend dependencies and deployment scripts
│   ├── package-lock.json           # Pinned dependency lockfile
│   ├── wrangler.jsonc              # Cloudflare Workers Static Assets SPA configuration
│   ├── vite.config.ts              # Vite 5 build configuration with code-splitting
│   ├── tailwind.config.js          # Tailwind design system configuration
│   ├── tsconfig.json               # TypeScript configuration
│   ├── index.html                  # Root HTML entry with preloads and meta headers
│   ├── src/                        # React feature components, hooks, and types
│   │   ├── components/             # Header, Footer, Station Map, Provenance Modal
│   │   ├── features/               # ReviewQueue, EpisodeDetail, Robustness, Meteorology, etc.
│   │   └── __tests__/              # 16 Vitest unit tests across 5 test files
│   └── public/
│       └── data/                   # Canonical static JSON exports (manifest, KPIs, episodes)
│
├── reports/                        # Audit figures, tables, and runtime screenshots
│   ├── phase2/                     # Statistical analysis figures and CSV summaries
│   ├── phase3/                     # Meteorological context figures and resolution audits
│   └── phaseB2/screenshots/        # 10 verified high-resolution UI screenshots
│
├── research/                       # Complete chronological engineering & release research archive
│   ├── INGESTION_IMPLEMENTATION_REPORT.md
│   ├── PHASE_2_ANALYSIS_REPORT.md
│   ├── PHASE_3_ANALYSIS_REPORT.md
│   ├── PHASE_4_PRODUCT_REPORT.md
│   ├── PHASE_5_1_FINAL_AUDIT.md
│   ├── PHASE_C_RELEASE_QA_REPORT.md
│   ├── PHASE_D_CLOUDFLARE_DEPLOYMENT_REPORT.md
│   └── PHASE_E_PORTFOLIO_CASE_STUDY.md
│
└── tools/                          # Developer automation & verification tooling
    ├── export_static_json.py       # Python export pipeline (DuckDB -> static JSON)
    ├── capture_frontend_screenshots.py # Playwright UI screenshot generator
    ├── qa_navigation_test.py       # 19-test Playwright navigation test suite
    ├── qa_hygiene_check.py         # Static asset security & hygiene scanner
    └── verify_public_deployment.py # 15-test live HTTPS Cloudflare edge verification suite
```

---

## 3. Publication Safety Audit

### Files Safe to Publish
1. **Source Code:** All Python analytical code (`src/`), React frontend code (`frontend/src/`), tests (`tests/`, `frontend/src/__tests__/`), and developer tools (`tools/`).
2. **Canonical Static Exports:** All 198 episode JSONs, summary JSONs, and manifests in `frontend/public/data/` (under 10 MB total).
3. **Telemetry & Parquet Data:** `data/raw/source_probe/*.csv` (~37 MB) and `data/processed/*.parquet` (~8.5 MB) can be included to guarantee turnkey offline execution of `pytest` without requiring external network calls.
4. **Research Archive:** All milestone audit reports in `research/`.
5. **Screenshots:** All genuine application screenshots in `reports/phaseB2/screenshots/`.

### Files Excluded via `.gitignore`
- `.venv/` (Local Python virtual environment)
- `node_modules/` and `frontend/node_modules/` (Local Node packages)
- `frontend/dist/` (Compiled build artifacts regenerated on `npm run build`)
- `.pytest_cache/` and `__pycache__/` (Python runtime caches)
- `.wrangler/` and `frontend/.wrangler/` (Cloudflare local deployment state)
- Temporary test directories (`test-results/`, `playwright-report/`)

### Static Hygiene Check Results
Scanned **410 static files** across `frontend/dist/` and `frontend/public/data/`:
- **0 secrets or API keys detected.**
- **0 personal Windows host paths (`C:\Users\...`) detected.**
- **0 local `file:///` URIs detected.**
- **100% UTF-8 validity.**

---

## 4. README Completeness Audit

The root [README.md](../README.md) covers all 14 required topics:

| Section | Evaluation / Status |
|---|---|
| **1. Project Overview & Problem** | Contrasts passive dashboards with quality-aware evidence intelligence |
| **2. Target Users & Value** | Identifies environmental consultancies, ESG teams, and researchers |
| **3. Live Application Link** | Prominently features `https://mumbai-airwatch.meetpokal.workers.dev` |
| **4. Six Application Areas** | Detailed breakdown of Areas A through F with visual screenshots |
| **5. Data Sources & Period** | 731 calendar days (2024–2025), 3 CAAQMS stations, 210,528 observations |
| **6. Analytical Architecture** | Python 3.12, DuckDB 1.x, Polars, Apache Arrow zero-copy pipelines |
| **7. Frontend Architecture** | React 18, TypeScript 5, Vite 5, Tailwind CSS, lazy-loaded ECharts/Leaflet |
| **8. Data Quality & Sensitivity** | Zero-imputation, Scenario A (raw) vs Scenario B (filtered), 75% daily screen |
| **9. ERA5 Spatial Limitations** | Mesoscale ~31 km grid cell, non-resolution of street-canyon turbulence |
| **10. Verified Findings** | 198 candidate episodes (193 robust, 4 sensitive, 1 outcome shift, 61 BLH-unpaired) |
| **11. Tests & Reproducibility** | Documents 72 pytest + 16 Vitest + 19 Playwright + 15 live edge tests |
| **12. Installation Guide** | Step-by-step instructions for Python, frontend development, and Wrangler |
| **13. Scientific Boundaries** | Screening reference vs statutory compliance, zero-imputation, BLH missingness |
| **14. Licensing & Attribution** | Distinguishes code license from OpenCity OGD and Copernicus Open Access |

---

## 5. Portfolio Case Study Summary

The portfolio document [PHASE_E_PORTFOLIO_CASE_STUDY.md](PHASE_E_PORTFOLIO_CASE_STUDY.md) has been created. It focuses on the engineering, analytical rigor, and operational value of the software:
- **Core Narrative:** How to prevent unvetted sensor anomalies from creating false regulatory panic, and how coupling meteorological ventilation provides necessary context for environmental analysis.
- **Strict Scientific Honesty:** Avoids claims of actual corporate financial savings, causal emitter attribution, public health improvements, or statutory legal compliance.

---

## 6. Curated Screenshot Recommendations

| Screenshot | File Path | Analytical Justification |
|---|---|---|
| **1. Project Cover** | `reports/phaseB2/screenshots/01_review_queue_desktop.png` | Shows the full application UI, KPI metrics summary (198 episodes), filter toolbar, and triage ledger |
| **2. Review Queue** | `reports/phaseB2/screenshots/01_review_queue_desktop.png` | Demonstrates multi-dimensional triage sorting, pollutant categorization, and disposition tags |
| **3. Episode Dossier** | `reports/phaseB2/screenshots/03_episode_evidence_dossier.png` | Demonstrates 15-minute continuous observation series, Scenario A vs B lines, and flagged interval table |
| **4. Robustness Matrix** | `reports/phaseB2/screenshots/04_robustness_sensitivity.png` | Demonstrates counterfactual quality filtering, concentration delta (`-25.57 µg/m³`), and exceedance shift |
| **5. Regional Meteorology** | `reports/phaseB2/screenshots/05_regional_meteorology.png` | Shows hourly ERA5 BLH and wind speed profiles, diagnostic threshold badges, and ventilation coefficient |
| **6. Daily Completeness** | `reports/phaseB2/screenshots/07_daily_completeness_inspector.png` | Shows the 96-slot intraday sampling barcode, 75% completeness screen, and CPCB distinction notice |

---

## 7. Data Provenance & Licensing Distinction

To ensure ethical and legal compliance upon public publication:
1. **Software Code:** Open source under the MIT License.
2. **Ground Sensor Telemetry:** Sourced from the [OpenCity India Urban Data Portal](https://data.opencity.in/dataset/a99667bf-a5b8-40ae-9553-1329847292f4), governed by the Government of India Open Government Data (OGD) license.
3. **ERA5 Meteorological Reanalysis:** Generated using Copernicus Climate Change Service (C3S) information, governed by the Copernicus Open Access Licence / CC-BY 4.0.

*No blanket proprietary or arbitrary copyright has been applied to third-party public datasets.*

---

## 8. Remaining Publication Risks & Mitigation

1. **Third-Party OpenStreetMap Tiles:** Leaflet requires internet access to fetch OSM base tiles. If an offline reviewer opens the app without internet, the map tiles will fail gracefully while all analytical views, tables, and ECharts render normally.
2. **CPCB Regulatory Conflation:** Addressed by prominent disclaimers across the UI, exported dossiers, and README clarifying that screening exceedances are retrospective research triage indicators, not formal statutory adjudications.
3. **Upstream ERA5 Missingness:** Addressed by contextual ledger alerts explaining that 61 episodes lack ventilation screening due to missing BLH parameters in the Copernicus archive across 181 calendar dates.

---

## 9. Conclusion

Mumbai AirWatch is completely prepared for Git initialization, GitHub repository publication, and portfolio integration. All deliverables, configurations, tests, and documentation are verified and in place.
