# Mumbai AirWatch — Phase 2 Analytical Methods & Mathematical Contracts

## 1. Executive Summary & Objective

This document defines the formal methodology, statistical contracts, and data-governance rules for **Phase 2: Quality-Aware Statistical Investigation** of Mumbai AirWatch. 

The core research question governing this investigation is:
> **"How much do monitoring-data quality problems change our understanding of pollution levels, high-pollution days, and differences between monitoring locations?"**

To answer this question without statistical bias or artificial fabrication, this methodology establishes strict, reproducible analytical standards:
1. **Zero-Imputation Contract:** Missing observations are never filled using linear interpolation, forward-filling, or mean imputation.
2. **Interval-Completeness Contract:** Daily aggregates require $\ge 75\%$ valid observations ($\ge 72$ of 96 intervals of 15 minutes). Sensitivity is audited at 64 intervals ($66.7\%$) and 84 intervals ($87.5\%$).
3. **Multi-Scenario Sensitivity Modeling:** Every statistical metric is computed across four distinct data-quality scenarios to isolate the exact empirical impact of sensor failures and unphysical artifacts.
4. **Reference Screening:** Observed concentrations are screened against Central Pollution Control Board (CPCB) National Ambient Air Quality Standards (NAAQS) 24-hour limits for PM2.5 ($60\ \mu\text{g/m}^3$) and PM10 ($100\ \mu\text{g/m}^3$) as screening benchmarks, not statutory compliance certifications.

---

## 2. Temporal Architecture & Observation Grains

### 2.1 Native Observation Grain
- **Temporal Resolution:** 15 minutes ($900\text{ seconds}$).
- **Daily Budget:** Exactly $24 \times 4 = 96$ intervals per full calendar day.
- **Timezone Contract:** All temporal boundaries are anchored to Indian Standard Time (`Asia/Kolkata`, UTC+05:30).
- **Temporal Horizon:** January 1, 2024 00:00:00 IST to December 31, 2025 23:45:00 IST (731 calendar days).
- **Expected Total Intervals per Station:**
  $$\text{Expected Intervals} = (366\text{ days in 2024} + 365\text{ days in 2025}) \times 96 = 70,176\text{ intervals}$$

### 2.2 Aggregation Horizons
- **Hourly Grain:** $H \in \{0, 1, \dots, 23\}$ IST. Requires $\ge 3$ valid intervals out of 4 ($75.0\%$).
- **Daily Grain:** Calendar date $D$ in `YYYY-MM-DD`. Requires $\ge 72$ valid intervals out of 96 ($75.0\%$).

---

## 3. The Zero-Imputation & Completeness Contract

### 3.1 Mathematical Rule
Let $x_{s, d, i}$ denote the measured concentration of parameter $x$ at station $s$ on calendar date $d$ during interval $i \in \{1, 2, \dots, 96\}$.
The indicator variable $v_{s, d, i}$ denotes whether the measurement is valid and non-null:
$$v_{s, d, i} = \begin{cases} 1, & \text{if } x_{s, d, i} \text{ is non-null and physically valid} \\ 0, & \text{otherwise} \end{cases}$$

The daily valid interval count is:
$$N_{s, d} = \sum_{i=1}^{96} v_{s, d, i}$$

The daily aggregated mean $\bar{X}_{s, d}$ is defined conditionally under the completeness threshold $\theta$:
$$\bar{X}_{s, d} = \begin{cases} \frac{1}{N_{s, d}} \sum_{i=1}^{96} v_{s, d, i} \cdot x_{s, d, i}, & \text{if } N_{s, d} \ge \theta \\ \text{NULL}, & \text{if } N_{s, d} < \theta \end{cases}$$

### 3.2 Threshold Specification
- **Primary Standard ($\theta = 72$):** $75.0\%$ completeness. Consistent with standard regulatory guidance (e.g., US EPA and CPCB guidelines requiring 75% completeness for valid representative averages).
- **Relaxed Sensitivity ($\theta = 64$):** $66.7\%$ completeness (two-thirds of the day). Tests whether missing monsoon intervals artificially exclude moderate days.
- **Strict Sensitivity ($\theta = 84$):** $87.5\%$ completeness. Tests whether high-confidence requirements alter station rankings.

### 3.3 Strict Imputation Prohibition
Under no circumstances are missing values substituted via:
- Forward-fill ($x_t = x_{t-1}$)
- Linear or spline interpolation
- Mean or median imputation
- Model-derived synthetic imputation

Artificial imputation distorts upper tails, reduces sample variance, and manufactures false confidence in unmonitored periods. If a day does not meet $\theta$, it is treated as missing data.

---

## 4. Quality Scenario Formulations

To measure the empirical sensitivity of findings to sensor flaws, the analytical engine maintains four isolated data streams:

```mermaid
flowchart TD
    RawParquet[Curated Parquet Lake\n210,528 Observations] --> ScenA[Scenario A: Baseline Observed\nDirect measurements]
    RawParquet --> ScenB[Scenario B: Sensor Reliability Filtered\nFlatlines & Saturations Masked]
    RawParquet --> ScenC[Scenario C: Pairwise Physical Consistency\nPM2.5 > PM10 Inversions Masked]
    ScenB --> ScenBC[Scenario B+C: Combined Quality Filtered\nFlatlines, Saturations & Inversions Masked]
```

### 4.1 Scenario A: Baseline Observed
- **Definition:** The curated observations as recorded by the ground monitors, without quality-event masking.
- **Role:** Represents standard naive reporting where published numbers are aggregated directly.

### 4.2 Scenario B: Sensor-Reliability Filtered
- **Definition:** Intervals identified in `data/processed/quality/sensor_reliability_events.csv` with issue types:
  - `flatline_candidate` ($\ge 96$ consecutive intervals of unchanging values)
  - `saturation_candidate` (unbroken hardware clip at $\ge 985\ \mu\text{g/m}^3$)
- **Action:** Any reading for the affected station, parameter, and timestamp interval is masked to `NULL`.
- **Role:** Evaluates whether sensor failure modes distort seasonal averages or high-pollution peaks.

### 4.3 Scenario C: Pairwise Physical Consistency Filtered
- **Physical Law:** Particulate matter $PM_{2.5}$ consists of fine particles with aerodynamic diameter $\le 2.5\ \mu\text{m}$. Particulate matter $PM_{10}$ consists of all particles $\le 10\ \mu\text{m}$. By definition:
  $$PM_{2.5} \subseteq PM_{10} \implies [PM_{2.5}] \le [PM_{10}]$$
- **Violation:** Any interval where $[PM_{2.5}] > [PM_{10}]$ represents a physical impossibility resulting from differential sensor calibration drift, optical hygroscopic swelling errors, or unsynchronized channel sampling.
- **Action:** Both $[PM_{2.5}]$ and $[PM_{10}]$ are masked to `NULL` for the violating interval.

### 4.4 Scenario B+C: Combined Quality Filtered
- **Definition:** Combines both sensor reliability exclusions (Scenario B) and physical consistency exclusions (Scenario C).
- **Role:** Represents the most conservative, scientifically sound data quality regime.

---

## 5. Exceedance Screening & High-Pollution Episode Detection

### 5.1 CPCB NAAQS Reference Limits
Ground monitoring daily averages are screened against CPCB 24-hour National Ambient Air Quality Standards:
- **$PM_{2.5}$ 24-Hour Standard:** $60.0\ \mu\text{g/m}^3$
- **$PM_{10}$ 24-Hour Standard:** $100.0\ \mu\text{g/m}^3$
- **$NO_2$ 24-Hour Standard:** $80.0\ \mu\text{g/m}^3$
- **$SO_2$ 24-Hour Standard:** $80.0\ \mu\text{g/m}^3$

An **exceedance day** occurs if and only if:
$$N_{s, d} \ge \theta \quad \land \quad \bar{X}_{s, d} > \text{NAAQS}_{\text{limit}}$$

### 5.2 Multi-Day Episode Run-Length Tracking
Episodes are identified as continuous runs of exceedance days:
- **Single-Day Exceedance:** Isolated 1-day spike.
- **Acute Episode:** Run length $L \ge 2$ consecutive calendar days.
- **Prolonged Episode:** Run length $L \ge 3$ consecutive calendar days.
- **Severe Episode:** Run length $L \ge 5$ consecutive calendar days.

### 5.3 Missing-Day Non-Bridging Rule
If a station has an invalid day ($N_{s, d} < \theta$) between two exceedance days:
$$\bar{X}_{d-1} > \text{Limit}, \quad \bar{X}_d = \text{NULL}, \quad \bar{X}_{d+1} > \text{Limit}$$
The sequence is **never** bridged into a 3-day episode. It is recorded as two distinct 1-day events. Bridging over missing days without evidence of unmeasured concentrations is statistically unsupportable.

---

## 6. Diurnal, Seasonal & Climatological Methodologies

### 6.1 Diurnal Profiles
For each hour $h \in \{0, 1, \dots, 23\}$, the distribution across all available days is evaluated using non-parametric order statistics:
- **Median ($P_{50}$):** Robust central tendency uninfluenced by isolated outliers.
- **Interquartile Range ($\text{IQR} = P_{75} - P_{25}$):** Measure of typical diurnal dispersion.
- **Tails ($P_{10}, P_{90}$):** Measures of extreme diurnal variability.

### 6.2 Climatological Season Tagging
Mumbai exhibits extreme seasonal variation driven by the South Asian monsoon and coastal marine boundary layer dynamics:
1. **Winter (December, January, February):** Shallow nocturnal boundary layer, continental outflow, thermal inversions, calm surface winds.
2. **Summer / Pre-Monsoon (March, April, May):** Increasing solar insolation, thermal convection, sea-breeze circulation.
3. **Monsoon (June, July, August, September):** Intense maritime south-westerly inflow, heavy rainfall, high relative humidity ($>80\%$), strong wet deposition / scavenging.
4. **Post-Monsoon (October, November):** Boundary layer contraction, transition from maritime to continental winds, initial stagnation.

### 6.3 Meteorological Relationships
Pearson correlation coefficients ($r$) are computed across paired 15-minute observations between ambient pollutants and meteorological parameters:
- Ambient Temperature (`at_deg_c`)
- Relative Humidity (`rh_percent`)
- Wind Speed (`ws_m_s`)
- Barometric Pressure (`bp_mm_hg`)

---

## 7. Automated Verification & Test Matrix

The analytical pipeline is verified via a 16-point unit and integration test suite (`tests/test_analysis.py`), testing:
- Temporal coverage and interval completeness calculations
- Parameter missingness rates and denominator preservation
- Strict enforcement of the 72/96 daily completeness threshold
- Sensitivity across 64 and 84 completeness thresholds
- Hourly 3/4 threshold enforcement
- Absolute zero-imputation guarantee
- Exact reproduction of Scenario A baseline
- Proper nullification under Scenario B sensor event masks
- Proper nullification under Scenario C pairwise inversions
- Combined Scenario B+C execution
- NAAQS exceedance classification accuracy
- Consecutive episode run-length detection ($L \ge 2, L \ge 3$)
- Strict breaking of episodes on missing calendar days
- Diurnal hour-of-day median and IQR aggregation
- Edge cases: all-null series, zero-length DataFrames, single-row inputs
- End-to-end analytical pipeline integration and file generation
