# Mumbai AirWatch — Phase 5.1: Final Scientific Consistency & Reproducibility Audit

**Document Date:** October 28, 2026  
**Auditor:** Antigravity Data Systems & Scientific Integrity Team  
**Workspace:** `MumbaiAirWatch` (repository root)
**Release Target:** Recruiter & Employer-Facing Portfolio Release  
**Status:** Complete, Verified, Fully Independent  
**Automated Regression Test Results:** 61 Passed / 61 Total (`pytest tests/`)  

---

## 1. Summary of Changes & File Inventory

This audit executed a focused pass resolving all remaining scientific inferences, threshold reconciliations, completeness attributions, sensitivity reconciliations, and environment dependencies:

| File Path | Nature of Change | Scientific / Technical Rationale |
| :--- | :--- | :--- |
| `src/analysis/episode_context.py` | **Code Logic & Wording** | Replaced unsupported inference suggesting localized emissions or optical drift for stagnation-not-met cases with neutral, evidence-bounded text. Preserved exact dual-threshold screen ($h_{\text{PBL}} > 600\text{ m}$ and $U_{10} > 3.5\text{ m/s}$). |
| `src/app/data_service.py` | **Bug Fix & Neutrality** | Aliased DuckDB columns for `load_era5_hourly_window` to resolve runtime BinderException. Neutralized edge status string. |
| `streamlit_app.py` | **UI Consistency & Attribution** | Updated Area A KPI banner, filter options, and Area F completeness inspector to reflect "Project-defined daily completeness screen: at least 72 of 96 expected 15-minute readings (75%)" and neutral help text. |
| `tests/test_meteorology.py` | **Test Assertions** | Updated `test_11` assertions to match neutral analyst recommendation text (`"Further investigation required"`). |
| `tests/test_product.py` | **Regression Coverage** | Added `test_13_load_era5_hourly_window_contract`, `test_14_neutral_stagnation_not_met_wording`, and `test_15_four_quality_sensitive_episodes_reconciliation`. Suite expanded from 58 to 61 tests. |
| `pyproject.toml` | **Dependency Declaration** | Added full dependencies (`duckdb`, `pyarrow`, `polars`, `streamlit`, `plotly`, `pytest`, `playwright`). |
| `requirements.txt` | **Environment Packaging** | Created clean, standalone requirements specification for isolated environment installation. |
| `capture_screenshots.py` | **Reproducibility** | Updated headless browser screenshot automation to use the project-local `.venv`. |
| `reports/phase4/screenshots/` | **Visual Verification** | Regenerated all 5 runtime UI screenshots via Playwright Edge headless. |
| `research/PHASE_5_EMPLOYER_RELEASE.md` | **Documentation Sync** | Synchronized case study details (Mulund West 2024-07-07), test counts (61), and isolated-environment commands. |

---

## 2. Scientific Inference Corrections & Evidence Bounding

### The Previous Inference Problem
Earlier documentation and automated action text stated that when elevated particulate readings coincided with high atmospheric ventilation (low stagnation), the elevated concentrations:
> *"point toward localized emission sources, site activity, or unflagged optical calibration drift; regional meteorology does not indicate stagnant accumulation."*

### Why This Was Scientifically Unsupported
1. **No Source Apportionment Instrument:** The CAAQMS stations measure total mass concentrations (PM2.5 and PM10) via beta attenuation or optical scattering. They do not perform chemical speciation, isotopic tracer analysis, or directional flux footprints.
2. **Mesoscale vs Microscale Discordance:** ECMWF ERA5 reanalysis operates on a ~31 km grid cell. Regional boundary-layer venting does not preclude microscale street-canyon recirculation, localized building wake stagnation, or localized surface friction stagnation.
3. **No Definitive Exclusion:** One cannot definitively rule out regional stagnation or prove that localized sources caused the spike without co-located secondary monitoring, sonic anemometers, or physical inspection logs.

### Evidence-Bounded Neutral Formulation
The classification, ledger, UI, and dossiers now explicitly state:
- **Disposition:** `"Further investigation required (regional stagnation screen not met)"`
- **Analyst Action:**
  > *"Further investigation required: Elevated particulate concentrations coincided with regional conditions that did not meet the configured stagnation screen. This screen does not identify pollution sources or establish why concentrations remained elevated; other atmospheric explanations and measurement issues remain possible and require independent evidence to distinguish."*
- **Scientific Caveat:** Regional stagnation is not claimed to be definitively ruled out as a potential factor.

---

## 3. Meteorological Threshold Reconciliation

An audit of the codebase, research reports, and specifications reconciled all threshold references:

### A. Implemented Diagnostic Screens & Exact Cutoffs

The analytical engine in `src/analysis/episode_context.py` implements two distinct meteorological screens against ECMWF ERA5 daily reanalysis:

| Screen Name | Parameter 1 (Mixing Depth) | Parameter 2 (Wind Speed) | Derived Ventilation ($V_c$) | Implemented Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Low-Dispersion / Stagnation Screen** | $h_{\text{PBL}} < 400.0\ \text{m}$ | $U_{10} < 2.2\ \text{m/s}$ | Typically $< 900\ \text{m}^2/\text{s}$ | Identifies candidate episodes coinciding with shallow thermal mixing and calm winds consistent with pollutant trapping. Tagged via `regional_low_dispersion_flag` (**55 episodes**). |
| **Ventilated Screen (Stagnation Screen Not Met)** | $h_{\text{PBL}} > 600.0\ \text{m}$ | $U_{10} > 3.5\ \text{m/s}$ | Implicitly $> 2,100\ \text{m}^2/\text{s}$ ($600 \times 3.5$) | Identifies candidate episodes where regional atmospheric conditions exhibited active vertical and horizontal dispersion. Tagged via `regional_stagnation_not_met_flag` (**1 episode**). |
| **Moderate / Intermediate Dispersion** | Between 400–600 m | Between 2.2–3.5 m/s | Mixed | Standard background dispersion where regional indicators are neither severely stagnant nor actively ventilated. (**142 episodes**). |

### B. Resolution of the 1,500 vs 2,000 m²/s Documentation Discrepancy
- In `research/PHASE_3_METEOROLOGICAL_METHODS.md`, the literature review cited $V_c \ge 1500\ \text{m}^2/\text{s}$ as a general rule-of-thumb for ventilated atmospheres, and $V_c > 2000\ \text{m}^2/\text{s}$ for maritime monsoon clearing.
- In the code's discrete screening logic, ventilation ($V_c$) is treated as a **derived product** ($V_c = h_{\text{PBL}} \times U_{10}$), not an independent third filtering gate.
- For the single candidate episode where the stagnation screen was not met (`EP-site_5413-pm10-20240707-097` on July 7, 2024 at Mulund West):
  - Actual mean BLH: **688.8 m** (> 600 m)
  - Actual mean wind speed: **4.37 m/s** (> 3.5 m/s)
  - Actual mean ventilation: **3,062.8 m²/s** (> 2,000 m²/s)
- All documentation and tests have been aligned to document the exact joint screen ($h_{\text{PBL}} > 600\text{ m}$ AND $U_{10} > 3.5\text{ m/s}$).

---

## 4. Completeness-Rule Attribution Audit

### Regulatory Fact-Check
- Central Pollution Control Board (CPCB) guidelines for National Ambient Air Quality Standards (NAAQS) specify that 24-hour compliance monitoring requires at least 16 hours of monitoring (equivalent to 66.7% coverage under manual gravimetric methods) or 75% completeness for certain continuous monitoring statistics.
- However, CPCB does not publish a statutory standard formally defining a "75% daily completeness contract" for automated multi-day episode candidate assembly from 15-minute CAAQMS telemetry.

### Corrected Attribution
To maintain strict documentation integrity:
- All references claiming a "CPCB 75% daily completeness contract" have been updated to:
  > **"Project-defined daily completeness screen: at least 72 of 96 expected 15-minute readings (75%)."**
- The documentation explicitly distinguishes the project's analytical eligibility rule from statutory regulatory compliance requirements.
- **Quarantined Station-Days Reconciled:** Across 2024–2025 (2,193 station-days across 3 stations), **442 station-days** recorded $< 72$ valid intervals and were quarantined before candidate episode assembly. This leaves **198 eligible candidate episodes**, all of which have 100% compliance with the $\ge 72$ interval requirement.

---

## 5. Reconciliation of the Four Quality-Sensitive Episodes

All four candidate episodes overlapping sensor quality events were traced through raw 15-minute observations and dual-scenario aggregations:

| Episode ID | Station | Parameter | Window | Flagged Saturation Intervals | Baseline Mean (Scenario A) | Filtered Mean (Scenario B) | Delta Shift ($\Delta$) | Screening Outcome Shift |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`EP-site_5413-pm10-20240416-088`** | Mulund W | PM10 | 2024-04-16 to 04-18 (3d) | 3 | $193.80\ \mu\text{g/m}^3$ | $184.67\ \mu\text{g/m}^3$ | $-9.13\ \mu\text{g/m}^3$ | Exceedance preserved under both scenarios. |
| **`EP-site_5413-pm10-20240518-094`** | Mulund W | PM10 | 2024-05-18 (1d) | 3 | $249.85\ \mu\text{g/m}^3$ | $223.38\ \mu\text{g/m}^3$ | $-26.47\ \mu\text{g/m}^3$ | Exceedance preserved under both scenarios. |
| **`EP-site_5413-pm10-20240603-095`** | Mulund W | PM10 | 2024-06-03 to 06-05 (3d) | 8 | $181.66\ \mu\text{g/m}^3$ | $156.09\ \mu\text{g/m}^3$ | $-25.57\ \mu\text{g/m}^3$ | **Outcome Inversion on Day 1:** 2024-06-03 drops from $113.73 \to 92.87\ \mu\text{g/m}^3$ (below $100\ \mu\text{g/m}^3$). Episode duration contracts from 3 to 2 days. |
| **`EP-site_5413-pm10-20241001-098`** | Mulund W | PM10 | 2024-10-01 to 10-02 (2d) | 4 | $135.60\ \mu\text{g/m}^3$ | $115.38\ \mu\text{g/m}^3$ | $-20.22\ \mu\text{g/m}^3$ | Exceedance preserved under both scenarios. |

### Reconciliation of Terms & Counts
- **Sensitivity Disposition Rule:** Assigned to any candidate episode that temporally overlaps $\ge 1$ documented sensor reliability event (saturation ceiling or flatline). Exactly **4 episodes** meet this rule.
- **Outcome Inversion Rule:** Flagged by `screening_outcome_changes_flag == True` when the daily mean crosses below the $100.0\ \mu\text{g/m}^3$ reference limit under Scenario B. Exactly **1 episode** meets this rule (`EP-site_5413-pm10-20240603-095`).
- **Elimination of Arbitrary Terms:** We eliminate terms like "material shift" or "significant shift" and report the exact numerical concentration deltas ($-9.13$ to $-26.47\ \mu\text{g/m}^3$) and interval counts (3 to 8 intervals).

---

## 6. Environment Independence & Isolation Verification

### Status of Virtual Environment
Previously, early prototype instructions referenced an external virtual environment.
In Phase 5.1:
1. Created an isolated project virtual environment at `.\.venv`.
2. Installed all required dependencies (`duckdb`, `pyarrow`, `polars`, `streamlit`, `plotly`, `pytest`, `playwright`).
3. Created [`requirements.txt`](../requirements.txt) and updated [`pyproject.toml`](../pyproject.toml).
4. Configured `capture_screenshots.py` to use `.\.venv\Scripts\python.exe`.
5. Ran full test suite strictly using the project-local `.venv`:
   ```powershell
   & ".\.venv\Scripts\pytest.exe" -v
   ```
   **Result:** 61 passed in 13.85 seconds with zero external workspace dependencies.

---

## 7. Acceptance Test Log & Reconciled Numbers

```
============================= test session starts =============================
platform win32 -- Python 3.14.8, pytest-9.2.0, pluggy-1.7.0
rootdir: .
configfile: pyproject.toml
testpaths: tests
collected 61 items

tests\test_analysis.py ................                                  [ 26%] (16/16)
tests\test_loader.py ................                                    [ 52%] (16/16)
tests\test_meteorology.py ..............                                 [ 75%] (14/14)
tests\test_product.py ...............                                    [100%] (15/15)

====================== 61 passed, 12 warnings in 13.85s =======================
```

### Complete Reconciled Disposition Accounting
- **Total Candidate Episodes Evaluated:** 198 (100.0%)
- **Reference-level finding remains elevated under both tested scenarios:** 193 (97.47%)
- **Screening result sensitive to flagged measurements:** 4 (2.02%)
- **Further investigation required (regional stagnation screen not met):** 1 (0.51%)
- **Insufficient evidence or coverage (among candidate episodes):** 0 (0.00%)
- **Quarantined station-days upstream:** 442 station-days
- **Regional low-dispersion context available:** 55 episodes
- **Regional stagnation not met flag:** 1 episode
- **Overlaps documented quality event:** 4 episodes
- **Daily outcome changes under sensitivity:** 1 episode

---

## 8. Remaining Limitations & Boundaries

1. **Reanalysis Resolution:** ECMWF ERA5 (~31 km grid) captures mesoscale Mumbai atmospheric stability, but cannot resolve hyper-local building wake or street-canyon dynamics.
2. **True Saturated Ambient Concentrations:** During the 8 intervals where optical PM10 sensors saturated at 1,000 µg/m³, true concentration is unmeasured and cannot be inferred without independent gravimetric physical filters.
3. **Regulatory Scope:** All comparisons evaluate project-defined reference screenings against published NAAQS daily numbers, not formal regulatory non-compliance rulings.
