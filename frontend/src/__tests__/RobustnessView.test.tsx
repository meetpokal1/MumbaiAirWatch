import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { RobustnessStandaloneView } from '@/features/robustness/RobustnessStandaloneView'
import * as api from '@/lib/data/api'
import type { EpisodeDetail, EpisodeSummaryItem } from '@/types'

const mockSensitiveEpisodes: EpisodeSummaryItem[] = [
  {
    episode_id: 'EP-site_5413-pm10-20240416-088',
    station_id: 'site_5413',
    station_name: 'Mulund West, Mumbai - MPCB',
    parameter: 'pm10_ug_m3',
    pollutant_label: 'PM10',
    start_date: '2024-04-16',
    end_date: '2024-04-18',
    duration_days: 3,
    peak_value: 184.2,
    mean_value: 122.5,
    reference_limit: 100.0,
    primary_review_disposition: 'Screening result sensitive to flagged measurements',
    dispersion_classification: 'MODERATE_DISPERSION',
    has_sensor_reliability_event: true,
    regional_low_dispersion_flag: false,
    regional_stagnation_not_met_flag: false,
    candidate_overlaps_quality_event_flag: true,
    screening_outcome_changes_flag: false,
    meteorological_data_available_flag: true,
    meteorological_data_unavailable_flag: false,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'Overlaps sensor audit flags.',
    suggested_analyst_action: 'Evaluate under Scenario B.',
  },
  {
    episode_id: 'EP-site_5413-pm10-20240518-094',
    station_id: 'site_5413',
    station_name: 'Mulund West, Mumbai - MPCB',
    parameter: 'pm10_ug_m3',
    pollutant_label: 'PM10',
    start_date: '2024-05-18',
    end_date: '2024-05-18',
    duration_days: 1,
    peak_value: 168.0,
    mean_value: 115.3,
    reference_limit: 100.0,
    primary_review_disposition: 'Screening result sensitive to flagged measurements',
    dispersion_classification: 'MODERATE_DISPERSION',
    has_sensor_reliability_event: true,
    regional_low_dispersion_flag: false,
    regional_stagnation_not_met_flag: false,
    candidate_overlaps_quality_event_flag: true,
    screening_outcome_changes_flag: false,
    meteorological_data_available_flag: true,
    meteorological_data_unavailable_flag: false,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'Overlaps sensor audit flags.',
    suggested_analyst_action: 'Evaluate under Scenario B.',
  },
  {
    episode_id: 'EP-site_5413-pm10-20240603-095',
    station_id: 'site_5413',
    station_name: 'Mulund West, Mumbai - MPCB',
    parameter: 'pm10_ug_m3',
    pollutant_label: 'PM10',
    start_date: '2024-06-03',
    end_date: '2024-06-05',
    duration_days: 3,
    peak_value: 289.0,
    mean_value: 179.8,
    reference_limit: 100.0,
    primary_review_disposition: 'Screening result sensitive to flagged measurements',
    dispersion_classification: 'UNKNOWN_METEOROLOGY',
    has_sensor_reliability_event: true,
    regional_low_dispersion_flag: false,
    regional_stagnation_not_met_flag: false,
    candidate_overlaps_quality_event_flag: true,
    screening_outcome_changes_flag: true,
    meteorological_data_available_flag: false,
    meteorological_data_unavailable_flag: true,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'The PM10 screening classification for June 3 changes when two saturation-candidate readings are excluded.',
    suggested_analyst_action: 'Evaluate under Scenario B. Exclude flagged saturation/flatline intervals and verify with secondary monitoring.',
  },
  {
    episode_id: 'EP-site_5413-pm10-20241001-098',
    station_id: 'site_5413',
    station_name: 'Mulund West, Mumbai - MPCB',
    parameter: 'pm10_ug_m3',
    pollutant_label: 'PM10',
    start_date: '2024-10-01',
    end_date: '2024-10-02',
    duration_days: 2,
    peak_value: 195.4,
    mean_value: 128.2,
    reference_limit: 100.0,
    primary_review_disposition: 'Screening result sensitive to flagged measurements',
    dispersion_classification: 'MODERATE_DISPERSION',
    has_sensor_reliability_event: true,
    regional_low_dispersion_flag: false,
    regional_stagnation_not_met_flag: false,
    candidate_overlaps_quality_event_flag: true,
    screening_outcome_changes_flag: false,
    meteorological_data_available_flag: true,
    meteorological_data_unavailable_flag: false,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'Overlaps sensor audit flags.',
    suggested_analyst_action: 'Evaluate under Scenario B.',
  },
]

const mockDetailCase: EpisodeDetail = {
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
    peak_value: 289.0,
    mean_value: 179.8,
    reference_limit: 100.0,
    primary_review_disposition: 'Screening result sensitive to flagged measurements',
    dispersion_classification: 'UNKNOWN_METEOROLOGY',
    has_sensor_reliability_event: true,
    regional_low_dispersion_flag: false,
    regional_stagnation_not_met_flag: false,
    candidate_overlaps_quality_event_flag: true,
    screening_outcome_changes_flag: true,
    meteorological_data_available_flag: false,
    meteorological_data_unavailable_flag: true,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'Exceedance caused by saturation readings.',
    suggested_analyst_action: 'Evaluate under Scenario B.',
  },
  robustness_metrics: {
    total_intervals: 288,
    valid_baseline_intervals: 264,
    valid_filtered_intervals: 256,
    baseline_mean: 181.7,
    filtered_mean: 156.1,
    delta_mean: -25.57,
    flagged_intervals_count: 8,
    flagged_intervals_pct: 2.78,
    baseline_exceedance: true,
    filtered_exceedance: true,
    interpretation_shift: 'Elevated finding preserved under quality filtering (concentration shifted by -25.57 µg/m³)',
  },
  overlapping_events: [
    {
      station_id: 'site_5413',
      parameter: 'pm10_ug_m3',
      issue_type: 'saturation_candidate',
      severity: 'warning',
      start_timestamp_local: '2024-06-03T23:15:00+05:30',
      end_timestamp_local: '2024-06-04T18:45:00+05:30',
      run_length_intervals: 8,
      run_length_hours: 2.0,
      repeated_or_measured_value: '1000.0',
      rule_threshold: 'pm10_ug_m3 >= 1000.0',
      source_file: 'mum-mulund-west-mpcb-2024-25.csv',
      source_line_start: 14879,
      source_line_end: 14957,
      details: 'Reading hit hardware saturation ceiling of 1000.0 µg/m³.',
    },
  ],
  era5_summary: {
    avg_blh: null,
    min_blh: null,
    avg_ws: 2.58,
    min_ws: 0.72,
    avg_vent: null,
    min_vent: null,
    avg_temp: 30.3,
    min_temp: 26.5,
    avg_rh: 74.9,
    min_rh: 58.0,
  },
  has_meteorology: false,
  observations_15min: [],
  meteorology_hourly: [],
  canonical_dossier_markdown: '# Markdown',
}

describe('Area C — RobustnessStandaloneView Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders loading state while episode detail is fetching', () => {
    vi.spyOn(api, 'getEpisodeDetail').mockImplementation(() => new Promise(() => {}))

    render(<RobustnessStandaloneView episodes={mockSensitiveEpisodes} />)

    expect(screen.getByTestId('robustness-loading')).toBeInTheDocument()
    expect(screen.getByText(/Loading robustness metrics for/i)).toBeInTheDocument()
  })

  it('renders successful data state with Scenario A vs Scenario B matrix', async () => {
    vi.spyOn(api, 'getEpisodeDetail').mockResolvedValue(mockDetailCase)

    render(<RobustnessStandaloneView episodes={mockSensitiveEpisodes} />)

    await waitFor(() => {
      expect(screen.getByTestId('robustness-content')).toBeInTheDocument()
    })

    // Verify key robustness figures
    expect(screen.getByText('Scenario A')).toBeInTheDocument()
    expect(screen.getByText('Scenario B')).toBeInTheDocument()
    expect(screen.getByText('264 of 288')).toBeInTheDocument()
    expect(screen.getByText('256 of 288')).toBeInTheDocument()
    expect(screen.getByText('-25.57 µg/m³')).toBeInTheDocument()
    expect(screen.getByText(/Crucial Scientific Distinctions Maintained/i)).toBeInTheDocument()
    expect(screen.getByText(/Overlapping Sensor Reliability Events \(1\)/i)).toBeInTheDocument()
  })

  it('renders failed data state when API request fails', async () => {
    vi.spyOn(api, 'getEpisodeDetail').mockRejectedValue(new Error('Network error loading static JSON'))

    render(<RobustnessStandaloneView episodes={mockSensitiveEpisodes} />)

    await waitFor(() => {
      expect(screen.getByTestId('robustness-error')).toBeInTheDocument()
    })

    expect(screen.getByText(/Network error loading static JSON/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Retry Request/i })).toBeInTheDocument()
  })

  it('allows switching between all 4 quality-sensitive episodes', async () => {
    const getDetailSpy = vi.spyOn(api, 'getEpisodeDetail').mockResolvedValue(mockDetailCase)

    render(<RobustnessStandaloneView episodes={mockSensitiveEpisodes} />)

    await waitFor(() => {
      expect(screen.getByTestId('robustness-content')).toBeInTheDocument()
    })

    // Confirm all 4 selection pills exist
    expect(screen.getByText('EP-site_5413-pm10-20240416-088')).toBeInTheDocument()
    expect(screen.getByText('EP-site_5413-pm10-20240518-094')).toBeInTheDocument()
    expect(screen.getByText('EP-site_5413-pm10-20240603-095')).toBeInTheDocument()
    expect(screen.getByText('EP-site_5413-pm10-20241001-098')).toBeInTheDocument()

    // Click another episode
    fireEvent.click(screen.getByText('EP-site_5413-pm10-20240416-088'))

    await waitFor(() => {
      expect(getDetailSpy).toHaveBeenCalledWith('EP-site_5413-pm10-20240416-088')
    })
  })
})
