# Mumbai AirWatch — Phase 4 User Guide: Pollution Episode Review & Evidence Intelligence

**Application:** Mumbai AirWatch Evidence-Driven Decision Support System  
**Version:** Phase 4 Production-Ready Local Deployment  
**Target Users:** Environmental Analysts, CAAQMS Operators, Regulatory Compliance Teams, ESG & Sustainability Auditors

---

## 1. Quickstart & Application Launch

### Prerequisites
- Python 3.11+ environment with `streamlit`, `duckdb`, `polars`, and `plotly` installed.
- Workspace root: repository root directory.

### Launch Command
Open PowerShell or Terminal, navigate to the repository root directory, and execute:

```powershell
# Navigate to repository root and run Streamlit:
streamlit run streamlit_app.py --server.port 8501
```

Once started, open your web browser to:
**`http://localhost:8501`**

To stop the server, press `Ctrl + C` in the PowerShell console.

---

## 2. Navigating the Interface

The application interface is divided into a **Sidebar Control Panel**, a **Top Operational KPI Banner**, and **Six Specialized Investigation Tabs**:

```
┌─────────────────┬────────────────────────────────────────────────────────┐
│  SIDEBAR        │  TOP KPI BANNER                                        │
│  - Station      │  [Total Episodes] [Sensitive] [Stagnant] [Anomalous]   │
│  - Pollutant    ├────────────────────────────────────────────────────────┤
│  - Category     │  TABS:                                                 │
│  - Year         │  [Area A] [Area B] [Area C] [Area D] [Area E] [Audit]  │
│  - Min Duration │                                                        │
│  - Protocol Info│                                                        │
└─────────────────┴────────────────────────────────────────────────────────┘
```

---

## 3. Step-by-Step Workflow Guide

### Step 1: Filter and Triage Candidate Episodes (Area A)
1. Go to the **Sidebar** to narrow down the review queue:
   - **Monitoring Station:** Select `All Stations`, `Bandra Kurla Complex`, `Borivali East`, or `Mulund West`.
   - **Pollutant Parameter:** Filter by `PM2.5` ($60\ \mu\text{g/m}^3$ reference) or `PM10` ($100\ \mu\text{g/m}^3$ reference).
   - **Primary Review Disposition:** Filter by specific operational triage outcomes:
     - `Reference-level finding remains elevated under both tested scenarios` (193 cases)
     - `Screening result sensitive to flagged measurements` (4 cases)
     - `Further investigation required (anomalous dispersion)` (1 case)
   - **Secondary Evidence / Context Flag:** Filter by contextual indicators:
     - `Regional low-dispersion indicators available` (55 cases)
     - `Regional stagnation screen not met` (1 case)
     - `Overlaps documented quality event` (4 cases)
     - `Screening outcome changes under sensitivity` (4 cases)
     - `Regional meteorology available` (137 cases)
     - `Regional meteorology unavailable` (61 cases)
   - **Minimum Duration:** Use the slider to isolate multi-day episodes (e.g. $\ge 3$ consecutive days).
2. Review the filtered queue in the **Area A: Review Queue** table.
3. Click **📥 Export Filtered Queue (CSV)** to download the table for spreadsheet analysis.

### Step 2: Select and Inspect an Episode (Area B)
1. In the **Select Episode to inspect in Evidence Dossier** dropdown (above the tabs), choose the candidate episode of interest.
   - *Example high-priority case:* `EP-site_5413-pm10-20240603-095` (Mulund West PM10 Saturation Episode).
   - *Example anomalous case:* `EP-site_5413-pm10-20240707-097` (Mulund West Anomalous Dispersion Spike).
2. Switch to **🔍 Area B: Episode Evidence Dossier**:
   - Check the **Executive Summary Cards** (Peak observed, duration, screening limit, dispersion state).
   - Read the **Analyst Determination / Suggested Action** callout box.
   - Inspect the **Interactive 15-Minute Observation Time Series**:
     - **Grey line:** Raw baseline observations (Scenario A).
     - **Blue line:** Quality-filtered observations (Scenario B).
     - **Red dashed line:** CPCB 24-hr reference threshold.
     - **Red 'x' markers:** Exact timestamps flagged as hardware saturation candidates ($1000\ \mu\text{g/m}^3$) or flatlines.
   - Check the **Overlapping Sensor Reliability Events Audit Trail** at the bottom of the tab for exact event start/end timestamps and affected channels.

### Step 3: Quantify Quality Sensitivity (Area C)
1. Switch to **⚖️ Area C: Robustness & Sensitivity**:
   - Compare the **Baseline Mean (Scenario A)** against the **Quality-Filtered Mean (Scenario B)**.
   - Review the **Mean Shift ($\Delta \mu$)** and the number/percentage of excluded intervals.
   - Check the **Scenario Screening Comparison Table** to see if filtering changes the exceedance outcome:
     - If both exceed $\rightarrow$ `Preserved under quality filtering (Robust Exceedance)`.
     - If filtered drops below reference $\rightarrow$ `Sensitivity detected: Filtered mean drops below reference level`.

### Step 4: Evaluate Regional Meteorological Context (Area D)
1. Switch to **🌤️ Area D: Regional Meteorology Context**:
   - Review the **Boundary Layer Height (BLH)**, **10m Wind Speed**, and **Ventilation Coefficient ($V_c = h_{PBL} \times U_{10}$)**.
   - Review the **Dispersion Regime**:
     - `STAGNANT_ATMOSPHERE`: $h_{PBL} < 400$ m, $U_{10} < 2.2$ m/s. Explains regional pollutant accumulation.
     - `VENTILATED_ATMOSPHERE`: $h_{PBL} > 600$ m, $U_{10} > 3.5$ m/s. Disproves stagnation; flags potential localized source.
     - `MODERATE_DISPERSION`: Intermediate regional conditions.
   - Note the **Mandatory Scientific & Spatial Caveats** callout box regarding the ~31 km reanalysis scale.

### Step 5: Export Defensible Evidence Dossiers (Area E)
1. Switch to **📄 Area E: Evidence Export**:
   - Click **📥 Download Evidence Dossier (Markdown .md)** for a portable, plaintext document with full audit trail and LaTeX equations.
   - Click **🌐 Download Standalone Evidence Dossier (HTML .html)** for a beautifully styled, self-contained report suitable for executive presentations, regulatory filings, or client deliverables.
   - Review the live markdown preview directly in the browser.

### Step 6: Verify Daily Completeness (Completeness Inspector)
1. Switch to **📊 Daily Completeness Inspector**:
   - Select any station, parameter, and calendar date.
   - Verify that the day meets the **75% daily completeness contract** ($\ge 72$ of 96 valid 15-minute intervals).
   - Demonstrates the handling of `Insufficient data for reliable screening` under zero-imputation principles.

---

## 4. Operational Best Practices & Governance Rules

1. **Never Impute Missing Data:** Do not interpolate missing intervals to artificially reach 72 readings.
2. **Never Claim Statutory Non-Compliance:** Use the standardized language: *"Screening indicates candidate episode exceeds CPCB 24-hr reference level in [Scenario A / Scenario B]."*
3. **Never Claim Inversion Without Soundings:** Distinguish between shallow mixing depth (modeled BLH) and vertical temperature inversions ($dT/dz > 0$).
4. **Secondary Monitor Verification:** Whenever an episode is flagged as `Sensitive to flagged measurements`, request raw sensor voltage logs or compare with adjacent CAAQMS stations before drawing compliance conclusions.
