/**
 * Mumbai AirWatch — Canonical TypeScript Types
 * Mapped 1:1 against Phase B1 Static JSON Data Contracts.
 */

// ============================================================================
// 1. Manifest Types
// ============================================================================

export interface StationRawFileMetadata {
  filename: string
  sha256: string
  source_url: string
  file_size_bytes: number
}

export interface StationMetadata {
  station_id: string
  station_code: string
  station_name: string
  agency: string
  latitude: number
  longitude: number
  elevation_m: number
  environment_type: string
  raw_file_metadata: StationRawFileMetadata
}

export interface Era5Coordinates {
  latitude: number
  longitude: number
}

export interface Era5ReanalysisMetadata {
  product_name: string
  provider: string
  request_coordinates: Era5Coordinates
  resolved_grid_coordinates: Era5Coordinates
  elevation_m: number
  spatial_resolution: string
  total_hourly_records: number
  raw_payload_sha256: string
  spatial_caveat: string
}

export interface TemporalScope {
  start_date: string
  end_date: string
  total_calendar_days: number
  sampling_interval_minutes: number
  expected_intervals_per_day: number
  total_expected_intervals_per_station: number
  total_expected_intervals_all_stations: number
}

export interface ScreeningReferenceThresholds {
  pm25_ug_m3: number
  pm10_ug_m3: number
  standard_name: string
  interpretation_rule: string
}

export interface CompletenessScreeningProtocol {
  rule_name: string
  required_intervals_per_day: number
  expected_intervals_per_day: number
  required_completeness_pct: number
  quarantined_station_days: number
  quarantine_policy: string
}

export interface MeteorologicalDispersionScreens {
  stagnation_screen: {
    max_boundary_layer_height_m: number
    max_wind_speed_ms: number
    description: string
  }
  ventilated_screen: {
    min_boundary_layer_height_m: number
    min_wind_speed_ms: number
    description: string
  }
}

export interface Manifest {
  schema_version: string
  export_version: string
  methodology_version: string
  generated_at_utc: string
  project_name: string
  project_description: string
  timezone: string
  temporal_scope: TemporalScope
  analytical_units: Record<string, string>
  screening_reference_thresholds: ScreeningReferenceThresholds
  completeness_screening_protocol: CompletenessScreeningProtocol
  meteorological_dispersion_screens: MeteorologicalDispersionScreens
  stations: StationMetadata[]
  era5_reanalysis_metadata: Era5ReanalysisMetadata
  data_provenance_and_licensing: {
    ground_monitoring: {
      source: string
      dataset_id: string
      license: string
    }
    meteorology: {
      source: string
      distributor: string
      license: string
    }
  }
  scientific_caveats: string[]
}

// ============================================================================
// 2. KPI Metrics Types
// ============================================================================

export interface PrimaryReviewDispositionDistribution {
  elevated_both_scenarios: number
  sensitive_to_flagged_measurements: number
  stagnation_screen_not_met: number
  insufficient_evidence_or_coverage: number
}

export interface SecondaryEvidenceContextFlagDistribution {
  regional_low_dispersion_indicators_available: number
  regional_stagnation_screen_not_met: number
  candidate_overlaps_documented_quality_event: number
  screening_outcome_changes_under_sensitivity: number
  regional_meteorology_available: number
  regional_meteorology_unavailable: number
  daily_completeness_screen_passed: number
}

export interface UpstreamQuarantineDiagnostics {
  total_station_days_in_corpus: number
  quarantined_station_days: number
  eligible_station_days: number
  quarantine_reason: string
}

export interface OperationalExecutionMetrics {
  automated_processing_coverage: string
  cases_flagged_for_specialized_followup: number
}

export interface KpiMetrics {
  schema_version: string
  total_candidate_episodes_assembled: number
  eligible_candidate_episodes_evaluated: number
  primary_review_disposition_distribution: PrimaryReviewDispositionDistribution
  primary_review_disposition_labels: Record<string, string>
  secondary_evidence_context_flag_distribution: SecondaryEvidenceContextFlagDistribution
  upstream_quarantine_diagnostics: UpstreamQuarantineDiagnostics
  operational_execution_metrics: OperationalExecutionMetrics
}

// ============================================================================
// 3. Episodes Summary Types
// ============================================================================

export type ParameterType = 'pm25_ug_m3' | 'pm10_ug_m3'

export type DispersionClass = 
  | 'STAGNANT_ATMOSPHERE'
  | 'VENTILATED_ATMOSPHERE'
  | 'MODERATE_DISPERSION'
  | 'UNKNOWN_METEOROLOGY'

export interface EpisodeSummaryItem {
  episode_id: string
  station_id: string
  station_name: string
  parameter: ParameterType
  pollutant_label: string
  start_date: string
  end_date: string
  duration_days: number
  peak_value: number
  mean_value: number
  reference_limit: number
  primary_review_disposition: string
  dispersion_classification: DispersionClass
  has_sensor_reliability_event: boolean
  regional_low_dispersion_flag: boolean
  regional_stagnation_not_met_flag: boolean
  candidate_overlaps_quality_event_flag: boolean
  screening_outcome_changes_flag: boolean
  meteorological_data_available_flag: boolean
  meteorological_data_unavailable_flag: boolean
  daily_completeness_screen_passed: boolean
  priority_shift_reason: string
  suggested_analyst_action: string
}

// ============================================================================
// 4. Daily Completeness Types
// ============================================================================

export interface DailyCompletenessDay {
  valid: number
  pct: number
  passes: boolean
  mask: string
}

export interface StationParameterCompleteness {
  days: Record<string, DailyCompletenessDay>
  total_days: number
  screen_passed_days: number
  quarantined_days: number
}

export interface DailyCompletenessDataset {
  schema_version: string
  expected_slots_per_day: number
  slot_interval_minutes: number
  timezone: string
  mask_encoding: string
  stations: Record<string, Record<ParameterType, StationParameterCompleteness>>
}

// ============================================================================
// 5. Episode Detail Types
// ============================================================================

export interface RobustnessMetrics {
  total_intervals: number
  valid_baseline_intervals: number
  valid_filtered_intervals: number
  baseline_mean: number
  filtered_mean: number
  delta_mean: number
  flagged_intervals_count: number
  flagged_intervals_pct: number
  baseline_exceedance: boolean
  filtered_exceedance: boolean
  interpretation_shift: string
}

export interface SensorReliabilityEvent {
  station_id: string
  parameter: string
  issue_type: string
  severity: string
  start_timestamp_local: string
  end_timestamp_local: string
  run_length_intervals: number
  run_length_hours: number
  repeated_or_measured_value: string
  rule_threshold: string
  source_file: string
  source_line_start: number
  source_line_end: number
  details: string
}

export interface Era5Summary {
  avg_blh: number | null
  min_blh: number | null
  avg_ws: number | null
  min_ws: number | null
  avg_vent: number | null
  min_vent: number | null
  avg_temp: number | null
  min_temp: number | null
  avg_rh: number | null
  min_rh: number | null
}

export interface ObservationInterval {
  t: string
  base: number | null
  filt: number | null
  flag: string
}

export interface HourlyMeteorologyRecord {
  t: string
  blh: number | null
  ws: number | null
  vent: number | null
  temp: number | null
  rh: number | null
  pres: number | null
}

export interface EpisodeDetail {
  schema_version: string
  episode_id: string
  case_metadata: EpisodeSummaryItem & Record<string, any>
  robustness_metrics: RobustnessMetrics
  overlapping_events: SensorReliabilityEvent[]
  era5_summary: Era5Summary
  has_meteorology: boolean
  observations_15min: ObservationInterval[]
  meteorology_hourly: HourlyMeteorologyRecord[]
  canonical_dossier_markdown: string
}
