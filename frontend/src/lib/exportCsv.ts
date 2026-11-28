import type { EpisodeSummaryItem } from '@/types'

export function exportEpisodesToCsv(episodes: EpisodeSummaryItem[], filename = 'mumbai_airwatch_filtered_episodes.csv'): void {
  if (episodes.length === 0) return

  const headers = [
    'episode_id',
    'station_id',
    'station_name',
    'parameter',
    'pollutant_label',
    'start_date',
    'end_date',
    'duration_days',
    'peak_value',
    'mean_value',
    'reference_limit',
    'primary_review_disposition',
    'dispersion_classification',
    'has_sensor_reliability_event',
    'regional_low_dispersion_flag',
    'regional_stagnation_not_met_flag',
    'candidate_overlaps_quality_event_flag',
    'screening_outcome_changes_flag',
    'meteorological_data_available_flag',
    'daily_completeness_screen_passed',
    'priority_shift_reason',
    'suggested_analyst_action',
  ]

  const escapeCell = (val: any): string => {
    if (val === null || val === undefined) return '""'
    const str = String(val).replace(/"/g, '""')
    return `"${str}"`
  }

  const csvRows: string[] = []
  csvRows.push(headers.join(','))

  for (const ep of episodes) {
    const row = headers.map((h) => escapeCell((ep as any)[h]))
    csvRows.push(row.join(','))
  }

  const csvString = csvRows.join('\r\n')
  const blob = new Blob([csvString], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.setAttribute('href', url)
  link.setAttribute('download', filename)
  link.style.visibility = 'hidden'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
