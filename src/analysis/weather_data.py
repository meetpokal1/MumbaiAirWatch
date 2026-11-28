"""Mumbai AirWatch — External Meteorological Reanalysis Acquisition & Provenance.

Acquires, validates, and caches ECMWF ERA5 hourly reanalysis data (via Open-Meteo Historical Archive API).
Strictly preserves source provenance, spatial resolution caveats, and ensures station-reported weather
fields are never overwritten.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import urllib.request
from typing import Any

import polars as pl

# Monitored station ground coordinates
STATION_COORDINATES = {
    "site_5810": {
        "name": "Bandra Kurla Complex",
        "latitude": 19.0657,
        "longitude": 72.8687,
        "elevation_m": 8.0,
    },
    "site_5113": {
        "name": "Borivali East",
        "latitude": 19.2291,
        "longitude": 72.8598,
        "elevation_m": 22.0,
    },
    "site_5413": {
        "name": "Mulund West",
        "latitude": 19.1764,
        "longitude": 72.9463,
        "elevation_m": 14.0,
    },
}

# Regional domain center for Mumbai Metropolitan Region
MUMBAI_REGIONAL_COORDS = {
    "latitude": 19.0760,
    "longitude": 72.8777,
}

REANALYSIS_METADATA = {
    "product_name": "ECMWF ERA5 Atmospheric Reanalysis",
    "provider": "European Centre for Medium-Range Weather Forecasts (ECMWF) via Open-Meteo Historical Archive API",
    "documentation_url": "https://confluence.ecmwf.int/pages/viewpage.action?pageId=185075432",
    "spatial_resolution": "0.25° x 0.25° (~28 km x 31 km at Mumbai latitude)",
    "temporal_resolution": "1 hour (60 minutes)",
    "timezone": "Asia/Kolkata (IST, UTC+05:30)",
    "data_type": "Atmospheric Reanalysis (Modelled assimilation of global satellite, radiosonde, and surface observations)",
    "variables": {
        "era5_temperature_2m_c": "2-metre air temperature in degrees Celsius (°C)",
        "era5_relative_humidity_2m_pct": "2-metre relative humidity in percent (%)",
        "era5_wind_speed_10m_ms": "10-metre horizontal wind speed in metres per second (m/s)",
        "era5_wind_direction_10m_deg": "10-metre wind direction in degrees (0-360°)",
        "era5_surface_pressure_hpa": "Atmospheric surface pressure in hectopascals (hPa)",
        "era5_boundary_layer_height_m": "Modelled boundary layer height in metres above ground level (m)",
        "era5_ventilation_coefficient_m2s": "Ventilation coefficient indicator (BLH * 10m wind speed, m²/s)",
    },
    "spatial_caveat": (
        "ERA5 is a mesoscale 31-km reanalysis product. It represents regional atmospheric boundary layer "
        "and background circulation conditions. It must NOT be treated as a localized microscale or street-canyon "
        "measurement at individual station coordinates. Stations separated by less than the grid resolution "
        "share identical or neighboring regional grid values."
    ),
}


def audit_grid_resolution() -> dict[str, Any]:
    """Audit how the three station ground coordinates map to the ERA5 0.25° reanalysis grid."""
    grid_audit = {}
    for st_id, info in STATION_COORDINATES.items():
        lat, lon = info["latitude"], info["longitude"]
        grid_lat = round(lat / 0.25) * 0.25
        grid_lon = round(lon / 0.25) * 0.25
        grid_audit[st_id] = {
            "station_name": info["name"],
            "station_coords": {"latitude": lat, "longitude": lon},
            "nearest_era5_grid_point": {"latitude": round(grid_lat, 2), "longitude": round(grid_lon, 2)},
        }

    # Inter-station ground distances (approximate Euclidean at Mumbai latitude: 1° lat ~ 111 km, 1° lon ~ 105 km)
    coords = list(STATION_COORDINATES.values())
    d_bkc_borivali_km = ((coords[0]["latitude"] - coords[1]["latitude"])**2 * 111**2 + (coords[0]["longitude"] - coords[1]["longitude"])**2 * 105**2)**0.5
    d_borivali_mulund_km = ((coords[1]["latitude"] - coords[2]["latitude"])**2 * 111**2 + (coords[1]["longitude"] - coords[2]["longitude"])**2 * 105**2)**0.5
    d_bkc_mulund_km = ((coords[0]["latitude"] - coords[2]["latitude"])**2 * 111**2 + (coords[0]["longitude"] - coords[2]["longitude"])**2 * 105**2)**0.5

    return {
        "stations": grid_audit,
        "inter_station_distances_km": {
            "BKC_to_Borivali_East": round(d_bkc_borivali_km, 2),
            "Borivali_East_to_Mulund_West": round(d_borivali_mulund_km, 2),
            "BKC_to_Mulund_West": round(d_bkc_mulund_km, 2),
        },
        "era5_grid_cell_dimension_km": "~28 km x 31 km",
        "grid_resolution_conclusion": (
            f"The maximum ground distance between any two stations is {round(d_bkc_borivali_km, 1)} km (BKC to Borivali), "
            f"which is less than or comparable to the diagonal span of a single ERA5 grid cell (~40 km). "
            f"Consequently, ERA5 variables capture shared mesoscale Mumbai air-basin conditions rather than independent local station weather."
        ),
    }


def fetch_or_load_era5_reanalysis(
    output_dir: str | Path,
    start_date: str = "2024-01-01",
    end_date: str = "2025-12-31",
    force_download: bool = False,
) -> pl.DataFrame:
    """Fetch or load cached hourly ERA5 reanalysis for the Mumbai domain.
    
    Returns a Polars DataFrame with columns:
    [timestamp_local, date, hour, era5_temperature_2m_c, era5_relative_humidity_2m_pct,
     era5_wind_speed_10m_ms, era5_wind_direction_10m_deg, era5_surface_pressure_hpa,
     era5_boundary_layer_height_m, era5_ventilation_coefficient_m2s]
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = out_dir / "mumbai_era5_hourly_2024_2025.parquet"
    manifest_path = out_dir / "reanalysis_provenance.json"

    if parquet_path.exists() and not force_download:
        return pl.read_parquet(parquet_path)

    # Acquire via Open-Meteo Historical Archive API
    lat = MUMBAI_REGIONAL_COORDS["latitude"]
    lon = MUMBAI_REGIONAL_COORDS["longitude"]
    url = (
        f"https://archive-api.open-meteo.com/v1/archive?"
        f"latitude={lat}&longitude={lon}&start_date={start_date}&end_date={end_date}&"
        f"hourly=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,surface_pressure,boundary_layer_height&"
        f"wind_speed_unit=ms&timezone=Asia%2FKolkata"
    )

    req = urllib.request.Request(url, headers={"User-Agent": "MumbaiAirWatch-Research/1.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw_bytes = resp.read()

    data = json.loads(raw_bytes.decode("utf-8"))
    hourly = data["hourly"]

    # Calculate sha256 checksum of raw payload
    raw_sha256 = hashlib.sha256(raw_bytes).hexdigest()

    times = hourly["time"]
    t2m = hourly["temperature_2m"]
    rh2m = hourly["relative_humidity_2m"]
    ws10m = hourly["wind_speed_10m"]
    wd10m = hourly["wind_direction_10m"]
    sp = hourly["surface_pressure"]
    blh = hourly["boundary_layer_height"]

    # Build Polars DataFrame
    df = pl.DataFrame({
        "timestamp_local": times,
        "era5_temperature_2m_c": t2m,
        "era5_relative_humidity_2m_pct": rh2m,
        "era5_wind_speed_10m_ms": ws10m,
        "era5_wind_direction_10m_deg": wd10m,
        "era5_surface_pressure_hpa": sp,
        "era5_boundary_layer_height_m": blh,
    })

    # Add date, hour, and ventilation coefficient (BLH * Wind Speed)
    # Ventilation coefficient indicates the rate at which air within the mixed layer is ventilated
    df = df.with_columns([
        pl.col("timestamp_local").str.slice(0, 10).alias("date"),
        pl.col("timestamp_local").str.slice(11, 2).cast(pl.Int32).alias("hour"),
        (pl.col("era5_boundary_layer_height_m") * pl.col("era5_wind_speed_10m_ms")).round(2).alias("era5_ventilation_coefficient_m2s"),
    ])

    # Save to Parquet
    df.write_parquet(parquet_path)

    # Save provenance manifest
    manifest = {
        **REANALYSIS_METADATA,
        "request_url": url,
        "request_coordinates": MUMBAI_REGIONAL_COORDS,
        "resolved_coordinates": {"latitude": data.get("latitude"), "longitude": data.get("longitude")},
        "elevation_m": data.get("elevation"),
        "start_date": start_date,
        "end_date": end_date,
        "total_hourly_records": len(df),
        "raw_payload_sha256": raw_sha256,
        "cached_parquet_file": str(parquet_path.name),
        "grid_resolution_audit": audit_grid_resolution(),
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    return df
