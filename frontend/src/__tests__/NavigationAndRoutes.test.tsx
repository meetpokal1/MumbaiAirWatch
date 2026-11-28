import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { Header } from '@/components/Header'
import type { Manifest } from '@/types'

const mockManifest: Manifest = {
  schema_version: '1.0.0',
  export_version: '1.0.0',
  methodology_version: 'Phase 5.1 Protocol',
  generated_at_utc: '2026-11-28T14:24:37Z',
  project_name: 'Mumbai AirWatch',
  project_description: 'Test description',
  timezone: 'Asia/Kolkata',
  temporal_scope: {
    start_date: '2024-01-01',
    end_date: '2025-12-31',
    total_calendar_days: 731,
    sampling_interval_minutes: 15,
    expected_intervals_per_day: 96,
    total_expected_intervals_per_station: 70176,
    total_expected_intervals_all_stations: 210528,
  },
  analytical_units: {},
  screening_reference_thresholds: {
    pm25_ug_m3: 60.0,
    pm10_ug_m3: 100.0,
    standard_name: 'CPCB NAAQS',
    interpretation_rule: 'Screening only',
  },
  completeness_screening_protocol: {
    rule_name: '75% Daily Screen',
    required_intervals_per_day: 72,
    expected_intervals_per_day: 96,
    required_completeness_pct: 75.0,
    quarantined_station_days: 442,
    quarantine_policy: 'quarantined',
  },
  meteorological_dispersion_screens: {
    stagnation_screen: { max_boundary_layer_height_m: 400, max_wind_speed_ms: 2.2, description: 'stagnant' },
    ventilated_screen: { min_boundary_layer_height_m: 600, min_wind_speed_ms: 3.5, description: 'ventilated' },
  },
  stations: [
    {
      station_id: 'site_5810',
      station_code: 'BKC',
      station_name: 'Bandra Kurla Complex, Mumbai - MPCB',
      agency: 'MPCB',
      latitude: 19.0657,
      longitude: 72.8687,
      elevation_m: 8.0,
      environment_type: 'Commercial',
      raw_file_metadata: {
        filename: 'test.csv',
        sha256: 'abc',
        source_url: 'https://example.com',
        file_size_bytes: 1000,
      },
    },
  ],
  era5_reanalysis_metadata: {
    product_name: 'ECMWF ERA5',
    provider: 'Open-Meteo',
    request_coordinates: { latitude: 19.076, longitude: 72.8777 },
    resolved_grid_coordinates: { latitude: 19.086115, longitude: 72.85291 },
    elevation_m: 6.0,
    spatial_resolution: '0.25° x 0.25°',
    total_hourly_records: 17544,
    raw_payload_sha256: 'hash',
    spatial_caveat: 'Mesoscale footprint note',
  },
  data_provenance_and_licensing: {
    ground_monitoring: { source: 'OpenCity', dataset_id: '123', license: 'OGD' },
    meteorology: { source: 'C3S', distributor: 'Open-Meteo', license: 'CC-BY' },
  },
  scientific_caveats: ['Test caveat 1'],
}

describe('Global Header & Navigation Shell', () => {
  it('renders branding and persistent historical archive label', () => {
    render(
      <MemoryRouter>
        <Header manifest={mockManifest} />
      </MemoryRouter>
    )

    expect(screen.getByText('Mumbai AirWatch')).toBeInTheDocument()
    expect(screen.getByText(/Historical Archive 2024–2025/i)).toBeInTheDocument()
  })

  it('renders navigation links to all six analytical areas', () => {
    render(
      <MemoryRouter>
        <Header manifest={mockManifest} />
      </MemoryRouter>
    )

    expect(screen.getByText('Review Queue')).toBeInTheDocument()
    expect(screen.getByText('Robustness & Sensitivity')).toBeInTheDocument()
    expect(screen.getByText('Regional Meteorology')).toBeInTheDocument()
    expect(screen.getByText('Evidence Export')).toBeInTheDocument()
    expect(screen.getByText('Completeness Inspector')).toBeInTheDocument()
  })
})
