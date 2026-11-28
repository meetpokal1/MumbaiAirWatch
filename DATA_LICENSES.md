# Mumbai AirWatch — Data Licensing & Attribution Notice

This document establishes the distinct licensing terms, ownership, and provenance for the software source code, third-party air quality telemetry, and atmospheric reanalysis datasets utilized in the **Mumbai AirWatch** project.

---

## 1. Project Software Code

- **Author / Developer:** Meet Pokal
- **Software License:** [MIT License](LICENSE)
- **Scope:** The MIT License applies **strictly and exclusively** to the original software code created for this project, including:
  - Python analytical pipelines, DuckDB queries, data parsers, and statistical models in `src/` and `tools/`.
  - React/TypeScript application components, hooks, styling, and configuration in `frontend/src/`.
  - Automated test suites in `tests/`, `frontend/src/__tests__/`, and `tools/`.
- **Exclusion:** The project software license **does NOT apply to, re-license, or claim copyright over** any third-party telemetry, reanalysis data, or external map assets.

---

## 2. In-Situ Ambient Air Quality Telemetry

- **Source Entity:** Central Pollution Control Board (CPCB) & Maharashtra Pollution Control Board (MPCB)
- **Distributor / Publisher:** OpenCity India (Urban Data Portal)
- **Catalog Dataset Title:** *Mumbai Hourly Air Quality Reports*
- **Catalog Dataset ID:** `a99667bf-a5b8-40ae-9553-1329847292f4`
- **Catalog URL:** [https://data.opencity.in/dataset/mumbai-hourly-air-quality-reports](https://data.opencity.in/dataset/mumbai-hourly-air-quality-reports)
- **Published License:** **Other (Public Domain) [`other-pd`]**
- **Attribution & Usage Notice:**
  - The telemetry files (`mum-bandra-kurla-complex-mpcb-2024-25.csv`, `mum-borivali-east-mpcb-2024-25.csv`, `mum-mulund-west-mpcb-2024-25.csv`) comprise public environmental records collected by CAAQMS stations and disseminated via OpenCity India.
  - The project does not assert ownership of these data records.
  - Telemetry is analyzed retrospectively for scientific and educational data-quality evaluation.
  - The raw dataset files are preserved in `data/raw/source_probe/` to ensure offline scientific reproducibility.

### Monitored Ground Stations Covered

| Station Identifier | Station Code | Station Name | Operating Agency | Coordinates |
|---|---|---|---|---|
| `site_5810` | `BKC` | Bandra Kurla Complex, Mumbai | MPCB | 19.0657° N, 72.8687° E |
| `site_5113` | `BORIVALI_E` | Borivali East, Mumbai | MPCB | 19.2291° N, 72.8598° E |
| `site_5413` | `MULUND_W` | Mulund West, Mumbai | MPCB | 19.1764° N, 72.9463° E |

---

## 3. Atmospheric Meteorological Reanalysis Data

- **Originator:** European Centre for Medium-Range Weather Forecasts (ECMWF)
- **Service:** Copernicus Climate Change Service (C3S)
- **Dataset Product:** *ERA5 Hourly Data on Single Levels from 1940 to Present*
- **Distributor / Retrieval API:** Open-Meteo Historical Weather Archive API
- **License:** **Copernicus Open Access Licence / Creative Commons Attribution 4.0 International (CC-BY 4.0)**
- **Citation & Mandatory Attribution Notice:**
  > *Data attribution: Derived from Copernicus Climate Change Service ERA5 atmospheric reanalysis data (2024-2025) accessed via Open-Meteo API.
- **Spatial Resolution & Usage Limitation:**
  - ERA5 single-level reanalysis is resolved at approximately $0.25^\circ \times 0.25^\circ$ (~28 km × 31 km at Mumbai's latitude), centered at grid coordinates $19.086115^\circ\text{ N}, 72.852910^\circ\text{ E}$ (elevation 6.0 m).
  - The reanalysis data represent mesoscale boundary layer height, background wind fields, and regional mixing depth across the Mumbai air basin.
  - ERA5 data must **not** be interpreted as hyper-local, in-situ station meteorological observations or street-canyon microclimate measurements.

---

## 4. Third-Party Libraries, Frameworks & Map Assets

The web application and analytical modules incorporate open-source libraries under their respective permissive licenses:

| Component / Library | Usage | License | Upstream Project |
|---|---|---|---|
| **DuckDB** | In-process columnar SQL database | MIT License | [duckdb.org](https://duckdb.org) |
| **Polars** | Fast dataframe processing | MIT License | [pola.rs](https://pola.rs) |
| **PyArrow** | Apache Arrow bindings | Apache License 2.0 | [arrow.apache.org](https://arrow.apache.org) |
| **React** | User interface rendering | MIT License | [react.dev](https://react.dev) |
| **Apache ECharts** | Interactive chart visualizations | Apache License 2.0 | [echarts.apache.org](https://echarts.apache.org) |
| **Leaflet** | Interactive geospatial mapping | BSD 2-Clause License | [leafletjs.com](https://leafletjs.com) |
| **OpenStreetMap** | Raster basemap tiles | ODbL / CC-BY-SA 2.0 | [openstreetmap.org](https://www.openstreetmap.org) |
| **Tailwind CSS** | Utility-first CSS styling | MIT License | [tailwindcss.com](https://tailwindcss.com) |
| **Lucide Icons** | SVG icon elements | ISC License | [lucide.dev](https://lucide.dev) |
| **Wrangler** | Cloudflare Workers CLI | MIT / Apache 2.0 | [cloudflare.com](https://workers.cloudflare.com) |

---

## 5. Non-Endorsement & Regulatory Boundary

- Central Pollution Control Board (CPCB), Maharashtra Pollution Control Board (MPCB), OpenCity India, ECMWF, and Copernicus do not endorse, sponsor, or certify Mumbai AirWatch.
- All episode triages and exceedance evaluations represent automated, retrospective research screening against published CPCB 24-hr NAAQS reference concentrations, not statutory legal non-compliance determinations.
