# Mumbai AirWatch — Phase 3 Meteorological Methods & Atmospheric Dispersion Contracts

## 1. Executive Summary & Objective

This document defines the scientific methodology, atmospheric dispersion metrics, and data-governance contracts for **Phase 3: Meteorological Context & Decision-Support Investigation** of Mumbai AirWatch.

The governing research question is:
> **"Do meteorological conditions help analysts contextualize pollution episodes and prioritize further investigation, beyond what pollution concentrations and sensor-quality checks alone reveal?"**

To answer this question without statistical overclaiming or physical misrepresentation, this methodology establishes strict scientific boundaries:
1. **Physical Boundary on Inversions:** A temperature inversion is a vertical temperature gradient ($dT/dz > 0$). In the absence of vertical sounding profiles (e.g., radiosondes or microwave radiometers), surface or reanalysis data must **never** be labeled as a temperature inversion. All vertical mixing dynamics are evaluated as **modelled atmospheric boundary layer height** or **dispersion context indicators**.
2. **Spatial Scale Recognition:** ECMWF ERA5 reanalysis provides regional mesoscale data at $0.25^\circ \times 0.25^\circ$ resolution ($\approx 28\text{ km} \times 31\text{ km}$). Because the monitored stations are separated by only 11 to 18 km, reanalysis outputs reflect shared regional air-basin conditions, not independent microscale weather.
3. **Non-Overwrite Guarantee:** External reanalysis fields are strictly segregated with an `era5_` prefix and never shadow or overwrite station-reported sensor observations.
4. **Temporal Autocorrelation Control:** Group comparisons between elevated and reference periods use a moving block-bootstrap procedure ($\text{block size} = 7\text{ days}$) to compute robust 95% confidence intervals that account for day-to-day weather persistence.

---

## 2. Meteorological Data Sources & Provenance

### 2.1 Station-Reported Ground Weather Channels
Curated from CPCB/MPCB station monitors in `data/processed/observations/`:
- `at_deg_c`: Ambient surface temperature (°C).
- `rh_percent`: Relative humidity (%).
- `ws_m_s`: Horizontal wind speed (m/s).
- `wd_deg`: Horizontal wind direction (0–360°).
- `sr_w_m2`: Solar radiation (W/m²).
- `bp_mm_hg`: Barometric pressure (mmHg).
- `rf_mm` / `tot_rf_mm`: Rainfall (mm).

### 2.2 External Atmospheric Reanalysis (ECMWF ERA5)
Acquired via the Open-Meteo Historical Archive API and cached locally in `data/processed/meteorology/`:
- **Product:** ECMWF ERA5 Atmospheric Reanalysis.
- **Provider:** European Centre for Medium-Range Weather Forecasts (ECMWF).
- **Temporal Horizon:** January 1, 2024 00:00:00 to December 31, 2025 23:00:00 IST (17,544 continuous hourly records).
- **Timezone:** `Asia/Kolkata` (IST, UTC+05:30).
- **Variables:**
  - `era5_boundary_layer_height_m`: Modelled boundary layer height ($h_{PBL}$, meters above ground level).
  - `era5_wind_speed_10m_ms`: 10-metre horizontal wind speed ($U_{10}$, m/s).
  - `era5_wind_direction_10m_deg`: 10-metre wind direction (°).
  - `era5_temperature_2m_c`: 2-metre air temperature ($T_{2m}$, °C).
  - `era5_relative_humidity_2m_pct`: 2-metre relative humidity ($RH_{2m}$, %).
  - `era5_surface_pressure_hpa`: Surface barometric pressure ($P_{sfc}$, hPa).
  - `era5_ventilation_coefficient_m2s`: Ventilation coefficient ($V_c = h_{PBL} \times U_{10}$, $\text{m}^2/\text{s}$).

---

## 3. Spatial Resolution Audit & Shared Grid-Cell Contract

### 3.1 Station Coordinates & Nearest Reanalysis Grid Points
Monitored station coordinates and their nearest $0.25^\circ$ ERA5 grid intersections:

| Station ID | Station Name | Ground Latitude | Ground Longitude | Ground Elevation | Nearest ERA5 Grid Intersection | Distance to Grid Center |
|---|---|---|---|---|---|---|
| `site_5810` | Bandra Kurla Complex | 19.0657° N | 72.8687° E | 8 m | (19.00° N, 72.75° E) | 14.5 km |
| `site_5113` | Borivali East | 19.2291° N | 72.8598° E | 22 m | (19.25° N, 72.75° E) | 11.7 km |
| `site_5413` | Mulund West | 19.1764° N | 72.9463° E | 14 m | (19.25° N, 73.00° E) | 9.8 km |

### 3.2 Inter-Station Ground Distances
- **BKC to Borivali East:** $18.3\text{ km}$
- **Borivali East to Mulund West:** $10.9\text{ km}$
- **BKC to Mulund West:** $14.8\text{ km}$

### 3.3 Mesoscale Spatial Scale Contract
The maximum ground distance between any two stations is $18.3\text{ km}$, which is substantially smaller than the diagonal span of a single ERA5 grid cell ($\approx 41.8\text{ km}$).
Therefore, ERA5 reanalysis fields capture the **regional mesoscale air-basin ventilation state** across Greater Mumbai. Reanalysis outputs must **never** be cited as independent, localized, station-level microclimate measurements.

---

## 4. Atmospheric Dispersion Indicators & Inversion Boundaries

### 4.1 Boundary Layer Height ($h_{PBL}$)
The planetary boundary layer height defines the vertical extent of turbulent mixing in the lower troposphere. In ERA5, $h_{PBL}$ is determined using a bulk Richardson number formulation ($Ri_{cr} = 0.25$).
- **Low Mixing Depth ($h_{PBL} < 400\text{ m}$):** Indicates limited vertical volume, concentrating surface emissions.
- **Moderate Mixing Depth ($400\text{ m} \le h_{PBL} \le 600\text{ m}$):** Typical transitional background.
- **High Mixing Depth ($h_{PBL} > 600\text{ m}$):** Enhanced vertical dilution.

### 4.2 Ventilation Coefficient ($V_c$)
The ventilation coefficient integrates vertical mixing depth and horizontal transport speed:
$$V_c = h_{PBL} \times U_{10} \quad [\text{m}^2/\text{s}]$$
- **Stagnant Dispersion ($V_c < 900\text{ m}^2/\text{s}$):** Severe atmospheric stagnation; low dilution rate.
- **Ventilated Regime ($V_c \ge 1,500\text{ m}^2/\text{s}$):** Strong horizontal clearing and convective venting.

### 4.3 Strict Scientific Boundary on Temperature Inversions
A temperature inversion is strictly defined by vertical atmospheric sounding data:
$$\frac{\partial T}{\partial z} > 0$$
Because the available datasets contain only surface observations and single-level reanalysis, vertical lapse rates cannot be computed.
- **Prohibited Claim:** Stating that an elevated pollution episode was "caused by a temperature inversion".
- **Permitted Claim:** Stating that elevated pollution coincided with "shallow boundary layer heights" or "stagnant atmospheric dispersion conditions".

---

## 5. Statistical Group Comparison Methodology

To evaluate whether weather conditions differ systematically between high-pollution and reference periods, observations are stratified by station and climatological season.

### 5.1 Stratification & Comparison Groups
- **Evaluated Parameters:** Daily PM2.5 (Threshold = $60.0\ \mu\text{g/m}^3$) and Daily PM10 (Threshold = $100.0\ \mu\text{g/m}^3$).
- **Elevated Group ($G_{elev}$):** Days meeting completeness ($\ge 72$ intervals) where $\bar{X} > \text{Reference}$.
- **Reference Group ($G_{ref}$):** Days meeting completeness where $\bar{X} \le \text{Reference}$.
- **Minimum Sample Criterion:** Comparisons are only evaluated if both $N_{elev} \ge 5$ and $N_{ref} \ge 5$ within the stratum.

### 5.2 Block-Bootstrap for Temporal Autocorrelation
Daily meteorological conditions exhibit multi-day persistence. Standard independent random sampling would underestimate standard errors.
To generate robust 95% confidence intervals for median differences:
1. Divide time series into contiguous $7$-day blocks.
2. Resample blocks with replacement for $B = 300$ iterations.
3. Compute bootstrap median difference:
   $$\Delta_{med}^{(b)} = \text{Median}(G_{elev}^{(b)}) - \text{Median}(G_{ref}^{(b)})$$
4. Extract the empirical 2.5th and 97.5th percentiles as the 95% confidence interval $[CI_{2.5}, CI_{97.5}]$.

---

## 6. Dual-Workflow Decision-Support Architecture

To measure the operational benefit of meteorological context, the engine implements two distinct review workflows:

```mermaid
flowchart TD
    Episode[Candidate Episode\nBaseline Daily Mean > NAAQS Ref] --> WF1{Workflow 1:\nQuality-Only Triage}
    Episode --> WF2{Workflow 2:\nQuality + Met Context Triage}
    
    WF1 -->|Sensor Event Detected| W1_Artifact[SUSPECT_SENSOR_ARTIFACT]
    WF1 -->|Peak > 2x Ref or L >= 5d| W1_High[HIGH_PRIORITY_POLLUTION]
    WF1 -->|L >= 2d| W1_Med[MEDIUM_PRIORITY_POLLUTION]
    WF1 -->|Single Day Spike| W1_Low[LOW_PRIORITY_POLLUTION]
    
    WF2 -->|Hardware Saturation / Flatline| W2_Reject[REJECT_SENSOR_ARTIFACT\nExclude from Compliance]
    WF2 -->|BLH < 400m AND Wind < 2.2 m/s| W2_Stagnant[CONCORDANT_STAGNATION_EPISODE\nDefensible Weather Backing]
    WF2 -->|BLH > 600m AND Wind > 3.5 m/s| W2_Anomalous[ANOMALOUS_DISPERSION_SPIKE\nAudit Local Source or Drift]
    WF2 -->|Moderate Background Met| W2_Routine[ROUTINE_EPISODE_REVIEW\nStandard Log Check]
```

### Workflow Prioritization Matrix

| Triage Category | Data Quality Evidence | Meteorological Dispersion State | Actionable Analyst Recommendation |
|---|---|---|---|
| **`REJECT_SENSOR_ARTIFACT`** | Overlaps flatline or saturation event | Irrelevant (Data compromised) | Exclude flagged intervals; recalculate daily mean under Scenario B; do not report as genuine violation. |
| **`CONCORDANT_STAGNATION_EPISODE`** | Valid data capture ($\ge 75\%$, no flags) | Shallow BLH ($<400\text{ m}$), Calm winds ($<2.2\text{ m/s}$) | Confirmed meteorologically plausible episode. Include in statutory/sustainability reporting with dispersion notes. |
| **`ANOMALOUS_DISPERSION_SPIKE`** | Valid data capture ($\ge 75\%$, no flags) | High BLH ($>600\text{ m}$), Strong winds ($>3.5\text{ m/s}$) | **High Investigation Priority**: High concentrations despite strong dispersion indicate potential localized emission surge or unflagged optical drift. |
| **`ROUTINE_EPISODE_REVIEW`** | Valid data capture ($\ge 75\%$, no flags) | Moderate background dispersion | Standard review against operational activity logs. |
