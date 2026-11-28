import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { ReviewQueueView } from '@/features/review/ReviewQueueView'
import type { EpisodeSummaryItem, KpiMetrics } from '@/types'

// Mock exportEpisodesToCsv
vi.mock('@/lib/exportCsv', () => ({
  exportEpisodesToCsv: vi.fn(),
}))

const mockKpiMetrics: KpiMetrics = {
  schema_version: '1.0.0',
  total_candidate_episodes_assembled: 198,
  eligible_candidate_episodes_evaluated: 198,
  primary_review_disposition_distribution: {
    elevated_both_scenarios: 193,
    sensitive_to_flagged_measurements: 4,
    stagnation_screen_not_met: 1,
    insufficient_evidence_or_coverage: 0,
  },
  primary_review_disposition_labels: {},
  secondary_evidence_context_flag_distribution: {
    regional_low_dispersion_indicators_available: 55,
    regional_stagnation_screen_not_met: 1,
    candidate_overlaps_documented_quality_event: 4,
    screening_outcome_changes_under_sensitivity: 1,
    regional_meteorology_available: 137,
    regional_meteorology_unavailable: 61,
    daily_completeness_screen_passed: 198,
  },
  upstream_quarantine_diagnostics: {
    total_station_days_in_corpus: 2193,
    quarantined_station_days: 442,
    eligible_station_days: 1751,
    quarantine_reason: 'quarantined',
  },
  operational_execution_metrics: {
    automated_processing_coverage: '100.0%',
    cases_flagged_for_specialized_followup: 5,
  },
}

const mockEpisodes: EpisodeSummaryItem[] = [
  {
    episode_id: 'EP-site_5810-pm10-20240101-116',
    station_id: 'site_5810',
    station_name: 'Bandra Kurla Complex, Mumbai - MPCB',
    parameter: 'pm10_ug_m3',
    pollutant_label: 'PM10',
    start_date: '2024-01-01',
    end_date: '2024-01-14',
    duration_days: 14,
    peak_value: 161.25,
    mean_value: 138.56,
    reference_limit: 100.0,
    primary_review_disposition: 'Reference-level finding remains elevated under both tested scenarios',
    dispersion_classification: 'STAGNANT_ATMOSPHERE',
    has_sensor_reliability_event: false,
    regional_low_dispersion_flag: true,
    regional_stagnation_not_met_flag: false,
    candidate_overlaps_quality_event_flag: false,
    screening_outcome_changes_flag: false,
    meteorological_data_available_flag: true,
    meteorological_data_unavailable_flag: false,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'Elevated across both scenarios.',
    suggested_analyst_action: 'Confirm validity before formal conclusion.',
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
    suggested_analyst_action: 'Inspect hardware saturation.',
  },
  {
    episode_id: 'EP-site_5413-pm10-20240707-097',
    station_id: 'site_5413',
    station_name: 'Mulund West, Mumbai - MPCB',
    parameter: 'pm10_ug_m3',
    pollutant_label: 'PM10',
    start_date: '2024-07-07',
    end_date: '2024-07-07',
    duration_days: 1,
    peak_value: 108.5,
    mean_value: 108.5,
    reference_limit: 100.0,
    primary_review_disposition: 'Further investigation required (regional stagnation screen not met)',
    dispersion_classification: 'VENTILATED_ATMOSPHERE',
    has_sensor_reliability_event: false,
    regional_low_dispersion_flag: false,
    regional_stagnation_not_met_flag: true,
    candidate_overlaps_quality_event_flag: false,
    screening_outcome_changes_flag: false,
    meteorological_data_available_flag: true,
    meteorological_data_unavailable_flag: false,
    daily_completeness_screen_passed: true,
    priority_shift_reason: 'Occurred during regional ventilation.',
    suggested_analyst_action: 'Investigate localized plumes.',
  },
]

describe('Area A — Review Queue Component', () => {
  it('renders KPI metrics sourced from exported JSON correctly', () => {
    render(
      <BrowserRouter>
        <ReviewQueueView
          episodes={mockEpisodes}
          kpiMetrics={mockKpiMetrics}
          manifest={null}
          loading={false}
        />
      </BrowserRouter>
    )

    // Check KPI counts
    expect(screen.getByText('198')).toBeInTheDocument()
    expect(screen.getByText('193')).toBeInTheDocument()
    expect(screen.getByText('4')).toBeInTheDocument()
    expect(screen.getAllByText('1').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('55')).toBeInTheDocument()
  })

  it('renders all episodes in the table by default', () => {
    render(
      <BrowserRouter>
        <ReviewQueueView
          episodes={mockEpisodes}
          kpiMetrics={mockKpiMetrics}
          manifest={null}
          loading={false}
        />
      </BrowserRouter>
    )

    expect(screen.getByText('EP-site_5810-pm10-20240101-116')).toBeInTheDocument()
    expect(screen.getByText('EP-site_5413-pm10-20240603-095')).toBeInTheDocument()
    expect(screen.getByText('EP-site_5413-pm10-20240707-097')).toBeInTheDocument()
  })

  it('filters episodes by search query', () => {
    render(
      <BrowserRouter>
        <ReviewQueueView
          episodes={mockEpisodes}
          kpiMetrics={mockKpiMetrics}
          manifest={null}
          loading={false}
        />
      </BrowserRouter>
    )

    const searchInput = screen.getByPlaceholderText(/search by episode id/i)
    fireEvent.change(searchInput, { target: { value: '095' } })

    expect(screen.getByText('EP-site_5413-pm10-20240603-095')).toBeInTheDocument()
    expect(screen.queryByText('EP-site_5810-pm10-20240101-116')).not.toBeInTheDocument()
  })

  it('shows empty filter state when no episodes match', () => {
    render(
      <BrowserRouter>
        <ReviewQueueView
          episodes={mockEpisodes}
          kpiMetrics={mockKpiMetrics}
          manifest={null}
          loading={false}
        />
      </BrowserRouter>
    )

    const searchInput = screen.getByPlaceholderText(/search by episode id/i)
    fireEvent.change(searchInput, { target: { value: 'NONEXISTENT_EPISODE' } })

    expect(screen.getByText(/no episodes matched your filter criteria/i)).toBeInTheDocument()
  })

  it('triggers CSV export on button click', async () => {
    const { exportEpisodesToCsv } = await import('@/lib/exportCsv')

    render(
      <BrowserRouter>
        <ReviewQueueView
          episodes={mockEpisodes}
          kpiMetrics={mockKpiMetrics}
          manifest={null}
          loading={false}
        />
      </BrowserRouter>
    )

    const exportBtn = screen.getByText(/export csv/i)
    fireEvent.click(exportBtn)

    expect(exportEpisodesToCsv).toHaveBeenCalled()
  })
})
