import React, { useState, useEffect } from 'react'
import type { EpisodeSummaryItem, EpisodeDetail } from '@/types'
import { getEpisodeDetail } from '@/lib/data/api'
import { RobustnessView } from './RobustnessView'

const FALLBACK_SENSITIVE_EPISODES: EpisodeSummaryItem[] = [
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

interface RobustnessStandaloneViewProps {
  episodes: EpisodeSummaryItem[]
}

export const RobustnessStandaloneView: React.FC<RobustnessStandaloneViewProps> = ({ episodes }) => {
  const fromProps = episodes.filter((e) => e.has_sensor_reliability_event)
  const sensitiveEpisodes = fromProps.length > 0 ? fromProps : FALLBACK_SENSITIVE_EPISODES
  const defaultId = 'EP-site_5413-pm10-20240603-095'

  const [selectedId, setSelectedId] = useState<string>(defaultId)
  const [detail, setDetail] = useState<EpisodeDetail | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (sensitiveEpisodes.length > 0 && (!selectedId || !sensitiveEpisodes.some((e) => e.episode_id === selectedId))) {
      const outcomeShift = sensitiveEpisodes.find((e) => e.screening_outcome_changes_flag)?.episode_id
      setSelectedId(outcomeShift ?? sensitiveEpisodes[0].episode_id)
    }
  }, [sensitiveEpisodes, selectedId])

  useEffect(() => {
    if (!selectedId) return
    setLoading(true)
    setError(null)
    let isCancelled = false

    getEpisodeDetail(selectedId)
      .then((d) => {
        if (!isCancelled) {
          setDetail(d)
          setLoading(false)
        }
      })
      .catch((err) => {
        if (!isCancelled) {
          console.error(`Failed to load detail for ${selectedId}:`, err)
          setError(err?.message || `Failed to load robustness metrics for ${selectedId}`)
          setLoading(false)
        }
      })

    return () => {
      isCancelled = true
    }
  }, [selectedId])

  return (
    <div className="space-y-6">
      <div className="pb-2 border-b border-slate-200">
        <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
          Area C — Robustness & Sensitivity Investigation
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          Evaluating the impact of sensor reliability anomalies across the 4 quality-sensitive candidate episodes.
        </p>
      </div>

      {/* Case Selector Pills */}
      <div className="space-y-2">
        <label className="text-xs font-semibold text-slate-700 uppercase tracking-wider block">
          Select Quality-Sensitive Episode to Inspect:
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {sensitiveEpisodes.map((ep) => {
            const isSelected = ep.episode_id === selectedId
            return (
              <button
                key={ep.episode_id}
                onClick={() => setSelectedId(ep.episode_id)}
                className={`p-3 rounded-lg border text-left transition-all shadow-xs ${
                  isSelected
                    ? 'border-teal-500 bg-teal-50/50 ring-1 ring-teal-500/20'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center justify-between text-[11px] mb-1">
                  <span className="font-mono font-semibold text-slate-800">{ep.episode_id}</span>
                  {ep.screening_outcome_changes_flag && (
                    <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-rose-100 text-rose-800">
                      Outcome Shifts
                    </span>
                  )}
                </div>
                <div className="text-xs font-medium text-slate-700">{ep.station_name.split(',')[0]}</div>
                <div className="text-[11px] text-slate-500 font-mono mt-0.5">
                  {ep.start_date} • {ep.duration_days}d • {ep.pollutant_label}
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Render Active Episode Robustness View */}
      {loading ? (
        <div data-testid="robustness-loading" className="py-16 text-center text-slate-500 text-xs space-y-2">
          <div className="w-6 h-6 border-2 border-teal-600 border-t-transparent rounded-full animate-spin mx-auto" />
          <p>Loading robustness metrics for {selectedId}...</p>
        </div>
      ) : error ? (
        <div data-testid="robustness-error" className="p-6 rounded-xl border border-rose-200 bg-rose-50 text-rose-800 text-xs space-y-3 text-center max-w-lg mx-auto my-6">
          <p className="font-semibold text-rose-900">{error}</p>
          <p className="text-[11px] text-rose-600">The episode detail file could not be retrieved from the archive.</p>
          <button
            onClick={() => setSelectedId((id) => `${id}`)}
            className="px-3.5 py-1.5 bg-rose-600 text-white font-medium rounded-lg text-xs hover:bg-rose-700 transition-colors shadow-2xs"
          >
            Retry Request
          </button>
        </div>
      ) : detail ? (
        <div data-testid="robustness-content">
          <RobustnessView detail={detail} />
        </div>
      ) : null}
    </div>
  )
}
