import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { EpisodeDetailView } from '@/features/episodes/EpisodeDetailView'
import type { EpisodeDetail } from '@/types'

const mockDetail: EpisodeDetail = {
  schema_version: '1.0.0',
  episode_id: 'EP-site_5413-pm10-20240603-095',
  case_metadata: {
    episode_id: 'EP-site_5413-pm10-20240603-095',
    station_id: 'site_5413',
    station_name: 'Mulund West, Mumbai - MPCB',
    parameter: 'pm10_ug_m3',
    pollutant_label: 'PM10',
    start_date: '2024-06-03',
    end_date: '2024-06-05',
    duration_days: 3,
    peak_value: 1000.0,
    mean_value: 125.4,
    reference_limit: 100.0,
    primary_review_disposition: 'Screening result sensitive to flagged measurements',
    dispersion_classification: 'MODERATE_DISPERSION',
    has_sensor_reliability_event: true,
    regional_low_dispersion_flag: false,
    regional_stagnation_not_met_flag: false,
    candidate_overlaps_quality_event_flag: true,
    screening_outcome_changes_flag: true,
    meteorological_data_available_flag: true,
    meteorological_data_unavailable_flag: false,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'Exceedance caused by saturation readings.',
    suggested_analyst_action: 'Neutral investigation recommendation.',
  },
  robustness_metrics: {
    total_intervals: 288,
    valid_baseline_intervals: 280,
    valid_filtered_intervals: 272,
    baseline_mean: 125.4,
    filtered_mean: 88.2,
    delta_mean: 37.2,
    flagged_intervals_count: 8,
    flagged_intervals_pct: 2.78,
    baseline_exceedance: true,
    filtered_exceedance: false,
    interpretation_shift: 'Exclusion of 8 saturation readings shifts finding from exceedance to compliant.',
  },
  overlapping_events: [
    {
      station_id: 'site_5413',
      parameter: 'pm10_ug_m3',
      issue_type: 'saturation_candidate',
      severity: 'warning',
      start_timestamp_local: '2024-06-03T23:30:00+05:30',
      end_timestamp_local: '2024-06-04T18:45:00+05:30',
      run_length_intervals: 8,
      run_length_hours: 2.0,
      repeated_or_measured_value: '1000.0',
      rule_threshold: 'pm10 >= 1000.0',
      source_file: 'mum-mulund-west-mpcb-2024-25.csv',
      source_line_start: 14880,
      source_line_end: 14957,
      details: 'Hit saturation ceiling of 1000.0 µg/m³.',
    },
  ],
  era5_summary: {
    avg_blh: 520.4,
    min_blh: 210.0,
    avg_ws: 2.8,
    min_ws: 1.2,
    avg_vent: 1450.0,
    min_vent: 252.0,
    avg_temp: 29.5,
    min_temp: 26.1,
    avg_rh: 78.0,
    min_rh: 65.0,
  },
  has_meteorology: true,
  observations_15min: [
    { t: '2024-06-03T00:00:00+05:30', base: 95.0, filt: 95.0, flag: 'VALID' },
    { t: '2024-06-03T23:30:00+05:30', base: 1000.0, filt: null, flag: 'SATURATION_SUSPECT' },
  ],
  meteorology_hourly: [
    { t: '2024-06-03T00:00', blh: 250.0, ws: 1.8, vent: 450.0, temp: 28.0, rh: 80, pres: 1005.0 },
  ],
  canonical_dossier_markdown: '# Mumbai AirWatch — Evidence Dossier\n## Case ID: EP-site_5413-pm10-20240603-095\n\nCanonical test dossier.',
}

vi.mock('@/lib/data/api', () => ({
  getEpisodeDetail: vi.fn().mockImplementation(() => Promise.resolve(mockDetail)),
}))

describe('Area B — Episode Detail View', () => {
  it('renders episode headers, station name, and primary review disposition', async () => {
    render(
      <MemoryRouter initialEntries={['/episodes/EP-site_5413-pm10-20240603-095']}>
        <Routes>
          <Route path="/episodes/:episodeId" element={<EpisodeDetailView manifest={null} />} />
        </Routes>
      </MemoryRouter>
    )

    expect(await screen.findByText('EP-site_5413-pm10-20240603-095')).toBeInTheDocument()
    expect(screen.getByText('Mulund West, Mumbai - MPCB')).toBeInTheDocument()
    expect(screen.getByText('Screening result sensitive to flagged measurements')).toBeInTheDocument()
    expect(screen.getByText('Neutral investigation recommendation.')).toBeInTheDocument()
  })

  it('renders observation series tabs and overlapping event warnings', async () => {
    render(
      <MemoryRouter initialEntries={['/episodes/EP-site_5413-pm10-20240603-095']}>
        <Routes>
          <Route path="/episodes/:episodeId" element={<EpisodeDetailView manifest={null} />} />
        </Routes>
      </MemoryRouter>
    )

    expect(await screen.findByText(/Overlapping Sensor Reliability Audit Events/i)).toBeInTheDocument()
    expect(screen.getByText('saturation_candidate')).toBeInTheDocument()
    expect(screen.getByText(/Hit saturation ceiling of 1000.0 µg\/m³/i)).toBeInTheDocument()
  })
})
