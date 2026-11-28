"""Mumbai AirWatch — Case Evidence Dossier Export Engine.

Generates standalone, defensible evidence dossiers in Markdown and HTML formats
for environmental analysts, regulatory review, and sustainability audits.
"""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

import polars as pl


def generate_markdown_dossier(
    case_record: dict[str, Any],
    robustness_metrics: dict[str, Any],
    overlapping_events: list[dict[str, Any]],
    era5_stats: dict[str, Any],
) -> str:
    """Generate a clean, standalone Markdown case evidence dossier."""
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    
    st_name = case_record.get("station_name", "Unknown Station")
    st_id = case_record.get("station_id", "Unknown ID")
    param = case_record.get("parameter", "Unknown Parameter")
    case_id = case_record.get("episode_id", "EP-UNKNOWN")
    start_dt = case_record.get("start_date", "Unknown")
    end_dt = case_record.get("end_date", "Unknown")
    duration = case_record.get("duration_days", 1)
    ref_limit = case_record.get("reference_limit", 60.0)
    category = case_record.get("primary_review_disposition", case_record.get("review_category", "Standard Review"))
    disp_class = case_record.get("dispersion_classification", "UNKNOWN")
    action = case_record.get("suggested_analyst_action", "Review against local logs")
    reason = case_record.get("priority_shift_reason", "")

    # Secondary context flags
    flags = []
    if case_record.get("regional_low_dispersion_flag"):
        flags.append("Regional low-dispersion indicators available")
    if case_record.get("candidate_overlaps_quality_event_flag"):
        flags.append("Overlaps documented quality event")
    if case_record.get("screening_outcome_changes_flag"):
        flags.append("Screening outcome changes under sensitivity")
    if case_record.get("regional_stagnation_not_met_flag"):
        flags.append("Regional stagnation screen not met")
    if case_record.get("meteorological_data_available_flag"):
        flags.append("Regional meteorology available")
    elif case_record.get("meteorological_data_unavailable_flag"):
        flags.append("Regional meteorology unavailable")
    flags_str = ", ".join(flags) if flags else "Standard background dispersion"

    events_md = ""
    if overlapping_events:
        events_md = "| Event ID | Issue Type | Start Time | End Time | Affected Intervals |\n"
        events_md += "|---|---|---|---|---|\n"
        for ev in overlapping_events:
            events_md += f"| {ev.get('event_id', '-')} | `{ev.get('issue_type', '-')}` | {ev.get('start_timestamp_local', '-')} | {ev.get('end_timestamp_local', '-')} | {ev.get('affected_intervals', '-')} |\n"
    else:
        events_md = "_No sensor reliability events flagged during this candidate episode window._\n"

    md = f"""# Mumbai AirWatch — Evidence Dossier
## Case ID: `{case_id}`

Generated: `{now_utc}`  
System: **Mumbai AirWatch — Evidence-Driven Decision Support System**

---

### 1. Executive Summary & Review Classification

| Property | Value |
|---|---|
| **Monitoring Station** | {st_name} (`{st_id}`) |
| **Monitored Parameter** | `{param}` |
| **Episode Timeframe** | `{start_dt}` to `{end_dt}` ({duration} day{'s' if duration > 1 else ''}) |
| **Reference Screening Level** | {ref_limit} µg/m³ (CPCB 24-hr Reference Standard) |
| **Primary Review Disposition** | **{category}** |
| **Secondary Context Flags** | {flags_str} |
| **Atmospheric Dispersion State** | `{disp_class}` |

> **Analyst Determination / Suggested Action:**  
> {action}  
> *Context:* {reason}

---

### 2. Quality Sensitivity & Robustness Audit

Comparison between **Scenario A (Baseline / Unfiltered)** and **Scenario B (Sensor-Reliability Filtered)**:

| Metric | Scenario A (Baseline) | Scenario B (Filtered) | Shift (Δ) | Interpretation |
|---|---|---|---|---|
| **Mean Concentration** | {robustness_metrics.get('baseline_mean', '-')} µg/m³ | {robustness_metrics.get('filtered_mean', '-')} µg/m³ | {robustness_metrics.get('delta_mean', '-')} µg/m³ | {robustness_metrics.get('interpretation_shift', '-')} |
| **Valid Observations** | {robustness_metrics.get('valid_baseline_intervals', '-')} / {robustness_metrics.get('total_intervals', '-')} | {robustness_metrics.get('valid_filtered_intervals', '-')} / {robustness_metrics.get('total_intervals', '-')} | -{robustness_metrics.get('flagged_intervals_count', 0)} ({robustness_metrics.get('flagged_intervals_pct', 0.0)}%) | Flagged intervals excluded |
| **Exceedance Screening** | {'Exceeds Reference' if robustness_metrics.get('baseline_exceedance') else 'Within Reference'} | {'Exceeds Reference' if robustness_metrics.get('filtered_exceedance') else 'Within Reference'} | - | Screening against CPCB daily standard |

#### Overlapping Sensor Reliability Events
{events_md}

---

### 3. Regional Meteorological Dispersion Context (ECMWF ERA5)

| Meteorological Parameter | Episode Mean | Episode Min | Unit | Dispersion Context |
|---|---|---|---|---|
| **Boundary Layer Height ($h_{{PBL}}$)** | {era5_stats.get('avg_blh', 'N/A')} | {era5_stats.get('min_blh', 'N/A')} | meters (m) | Regional mixing depth across Mumbai air basin |
| **10m Wind Speed ($U_{{10}}$)** | {era5_stats.get('avg_ws', 'N/A')} | {era5_stats.get('min_ws', 'N/A')} | m/s | Horizontal advection velocity |
| **Ventilation Coefficient ($V_c$)** | {era5_stats.get('avg_vent', 'N/A')} | {era5_stats.get('min_vent', 'N/A')} | m²/s | $V_c = h_{{PBL}} \\times U_{{10}}$ |
| **2m Ambient Temperature** | {era5_stats.get('avg_temp', 'N/A')} | {era5_stats.get('min_temp', 'N/A')} | °C | Regional thermal baseline |
| **2m Relative Humidity** | {era5_stats.get('avg_rh', 'N/A')} | {era5_stats.get('min_rh', 'N/A')} | % | Moisture and hygroscopic growth factor |

#### Mandatory Scientific & Spatial Caveats
1. **Mesoscale Reanalysis Scale:** ERA5 reanalysis data represents a ~31 km spatial grid cell covering the Mumbai metropolitan area. The three monitoring stations (BKC, Borivali East, Mulund West) are situated 11–18 km apart and share regional air-basin atmospheric dispersion indicators. ERA5 does not resolve localized microclimates, street canyons, or immediate industrial boundary layers, and must not be presented as independent local station weather measurements.
2. **Boundary Layer vs Inversion Soundings:** Stagnant dispersion regimes are identified by low boundary layer height ($h_{{PBL}} < 400$ m) and calm winds ($U_{{10}} < 2.2$ m/s). This indicates coincidence with regional indicators consistent with reduced dispersion, not a verified temperature inversion ($dT/dz > 0$), which requires vertical atmospheric radiosonde soundings.
3. **Screening vs Official Compliance:** This audit performs project-defined reference-level screening against CPCB 24-hr standards (PM2.5: 60 µg/m³, PM10: 100 µg/m³). It does not constitute an official regulatory compliance determination, non-compliance finding, or statutory legal adjudication. The daily mean remains above the reference under both tested scenarios where indicated; confirm measurement validity, coverage and applicable assessment requirements before drawing a formal regulatory conclusion.

---

### 4. Traceability & Chain of Custody

- **Ground Station Data Provenance:** CPCB / MPCB continuous monitoring stations via OpenCity Mumbai Hourly Air Quality Reports collection.
- **Canonical Parquet Archive:** Partitioned by `station_id` and `year` with strict schema validation and SHA-256 integrity verification.
- **Processing Engine:** Zero-imputation DuckDB 1.x pipeline; missing sensor records are preserved as true nulls.
- **Report Status:** Final Evidence Dossier for Case `{case_id}`.
"""
    return md


def generate_html_dossier(
    case_record: dict[str, Any],
    robustness_metrics: dict[str, Any],
    overlapping_events: list[dict[str, Any]],
    era5_stats: dict[str, Any],
) -> str:
    """Generate a self-contained, beautifully styled HTML case evidence dossier."""
    md_content = generate_markdown_dossier(case_record, robustness_metrics, overlapping_events, era5_stats)
    
    # Simple, high-quality HTML template with embedded styling
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Evidence Dossier — {case_record.get('episode_id', 'Case')}</title>
<style>
    body {{
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        line-height: 1.6;
        color: #1e293b;
        background-color: #f8fafc;
        padding: 40px 20px;
        margin: 0;
    }}
    .container {{
        max-width: 900px;
        margin: 0 auto;
        background: #ffffff;
        padding: 48px;
        border-radius: 12px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1);
        border: 1px solid #e2e8f0;
    }}
    h1 {{
        color: #0f172a;
        font-size: 26px;
        margin-top: 0;
        border-bottom: 2px solid #3b82f6;
        padding-bottom: 12px;
    }}
    h2 {{
        color: #334155;
        font-size: 18px;
        margin-top: -6px;
        margin-bottom: 24px;
        font-weight: 500;
    }}
    h3 {{
        color: #1e293b;
        font-size: 18px;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 8px;
        margin-top: 32px;
    }}
    h4 {{
        color: #475569;
        font-size: 15px;
        margin-top: 20px;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        margin: 16px 0;
        font-size: 14px;
    }}
    th, td {{
        padding: 10px 14px;
        text-align: left;
        border-bottom: 1px solid #e2e8f0;
    }}
    th {{
        background-color: #f1f5f9;
        color: #334155;
        font-weight: 600;
    }}
    blockquote {{
        margin: 16px 0;
        padding: 14px 20px;
        background-color: #eff6ff;
        border-left: 4px solid #3b82f6;
        border-radius: 4px;
        color: #1e40af;
    }}
    code {{
        background-color: #f1f5f9;
        color: #0f172a;
        padding: 2px 6px;
        border-radius: 4px;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 13px;
    }}
    .badge {{
        display: inline-block;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 12px;
        font-weight: 600;
        background-color: #dbeafe;
        color: #1e40af;
    }}
    .footer {{
        margin-top: 40px;
        padding-top: 20px;
        border-top: 1px solid #e2e8f0;
        font-size: 12px;
        color: #64748b;
        text-align: center;
    }}
</style>
</head>
<body>
<div class="container">
    <div style="float: right;">
        <span class="badge">{case_record.get('primary_review_disposition', case_record.get('review_category', 'Review'))}</span>
    </div>
    <h1>Mumbai AirWatch — Evidence Dossier</h1>
    <h2>Case ID: <code>{case_record.get('episode_id', 'EP-UNKNOWN')}</code></h2>
    <p><em>Station: {case_record.get('station_name', '')} | Pollutant: <code>{case_record.get('parameter', '')}</code> | Window: {case_record.get('start_date', '')} to {case_record.get('end_date', '')}</em></p>

    <blockquote>
        <strong>Analyst Determination / Suggested Action:</strong><br>
        {case_record.get('suggested_analyst_action', '')}<br>
        <small><em>{case_record.get('priority_shift_reason', '')}</em></small>
    </blockquote>

    <h3>1. Quality Sensitivity & Robustness Audit</h3>
    <table>
        <thead>
            <tr>
                <th>Scenario</th>
                <th>Mean (µg/m³)</th>
                <th>Valid Readings</th>
                <th>Reference Limit</th>
                <th>Screening Outcome</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>Scenario A (Baseline)</strong></td>
                <td>{robustness_metrics.get('baseline_mean', '-')}</td>
                <td>{robustness_metrics.get('valid_baseline_intervals', '-')} / {robustness_metrics.get('total_intervals', '-')}</td>
                <td>{case_record.get('reference_limit', 60.0)} µg/m³</td>
                <td>{'Exceeds Reference' if robustness_metrics.get('baseline_exceedance') else 'Within Reference'}</td>
            </tr>
            <tr>
                <td><strong>Scenario B (Quality-Filtered)</strong></td>
                <td>{robustness_metrics.get('filtered_mean', '-')}</td>
                <td>{robustness_metrics.get('valid_filtered_intervals', '-')} / {robustness_metrics.get('total_intervals', '-')}</td>
                <td>{case_record.get('reference_limit', 60.0)} µg/m³</td>
                <td>{'Exceeds Reference' if robustness_metrics.get('filtered_exceedance') else 'Within Reference'}</td>
            </tr>
        </tbody>
    </table>
    <p><strong>Sensitivity Finding:</strong> <code>{robustness_metrics.get('interpretation_shift', '')}</code> (Mean shift: <code>{robustness_metrics.get('delta_mean', 0.0)} µg/m³</code>; {robustness_metrics.get('flagged_intervals_count', 0)} intervals excluded).</p>

    <h3>2. Regional Meteorological Context (ECMWF ERA5)</h3>
    <table>
        <thead>
            <tr>
                <th>Parameter</th>
                <th>Episode Mean</th>
                <th>Unit</th>
                <th>Dispersion Interpretation</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td>Boundary Layer Height ($h_{{PBL}}$)</td>
                <td><strong>{era5_stats.get('avg_blh', 'N/A')}</strong></td>
                <td>meters (m)</td>
                <td>Regional atmospheric vertical mixing depth</td>
            </tr>
            <tr>
                <td>10m Wind Speed ($U_{{10}}$)</td>
                <td><strong>{era5_stats.get('avg_ws', 'N/A')}</strong></td>
                <td>m/s</td>
                <td>Horizontal advection speed</td>
            </tr>
            <tr>
                <td>Ventilation Coefficient ($V_c$)</td>
                <td><strong>{era5_stats.get('avg_vent', 'N/A')}</strong></td>
                <td>m²/s</td>
                <td>Horizontal × Vertical dispersion capacity</td>
            </tr>
        </tbody>
    </table>
    <p><strong>Dispersion Regime:</strong> <code>{case_record.get('dispersion_classification', '')}</code></p>

    <h3>3. Scientific Boundaries & Legal Notice</h3>
    <ul>
        <li><strong>Spatial Resolution:</strong> Regional ERA5 reanalysis (~31 km) captures urban air-basin dispersion indicators, not localized street-canyon microclimate, and must not be presented as independent local station weather measurements.</li>
        <li><strong>Thermal Soundings:</strong> Shallow boundary layer height indicates low dispersion capacity, not a verified temperature inversion ($dT/dz > 0$).</li>
        <li><strong>Regulatory Status:</strong> Project-defined reference screening against CPCB 24-hr standards; not a statutory compliance determination or formal adjudication. The daily mean remains above the reference under both tested scenarios where indicated; confirm measurement validity, coverage and applicable assessment requirements before drawing a formal regulatory conclusion.</li>
    </ul>

    <div class="footer">
        Mumbai AirWatch — Empirical Data Pipeline & Evidence Intelligence Product | DuckDB 1.x Architecture
    </div>
</div>
</body>
</html>
"""
    return html
