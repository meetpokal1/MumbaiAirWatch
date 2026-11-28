import React, { useEffect, useState, useMemo } from 'react'
import { useParams, Link } from 'react-router-dom'
import type { EpisodeDetail, Manifest } from '@/types'
import { getEpisodeDetail } from '@/lib/data/api'
import {
  formatConcentration,
  formatDateRange,
  getDispositionBadgeClass,
} from '@/lib/utils'
import { EChartsComponent } from '@/components/EChartsComponent'
import {
  ArrowLeft,
  AlertCircle,
  Clock,
  Sliders,
  CloudSun,
  FileText,
  ShieldCheck,
  ShieldAlert,
} from 'lucide-react'

// Sub-feature tabs for modular inspection
import { RobustnessView } from '@/features/robustness/RobustnessView'
import { MeteorologyView } from '@/features/meteorology/MeteorologyView'
import { EvidenceExportView } from '@/features/evidence/EvidenceExportView'

interface EpisodeDetailViewProps {
  manifest: Manifest | null
}

type TabType = 'series' | 'robustness' | 'meteorology' | 'export'

export const EpisodeDetailView: React.FC<EpisodeDetailViewProps> = ({ manifest }) => {
  const { episodeId } = useParams<{ episodeId: string }>()
  const [detail, setDetail] = useState<EpisodeDetail | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<TabType>('series')

  useEffect(() => {
    if (!episodeId) return
    setLoading(true)
    setError(null)

    getEpisodeDetail(episodeId)
      .then((data) => {
        setDetail(data)
        setLoading(false)
      })
      .catch((err) => {
        setError(err.message || 'Failed to load episode evidence record.')
        setLoading(false)
      })
  }, [episodeId])

  // ECharts Option for 15-Minute Observation Time Series
  const chartOption = useMemo(() => {
    if (!detail) return {}

    const obs = detail.observations_15min
    const timestamps = obs.map((o) => o.t.replace('T', ' ').slice(0, 16))
    const baselineData = obs.map((o) => (o.base !== null ? o.base : null))
    const filteredData = obs.map((o) => (o.filt !== null ? o.filt : null))
    const refLimit = detail.case_metadata.reference_limit

    // Find intervals with quality flags
    const flaggedPoints = obs
      .map((o, idx) => {
        if (o.flag && o.flag !== 'VALID' && o.flag !== 'VALID_DAILY_DATA') {
          return {
            name: o.flag,
            coord: [timestamps[idx], o.base ?? 0],
            value: o.flag,
          }
        }
        return null
      })
      .filter(Boolean)

    // Vertical dashed marker lines at flagged timestamps
    const flaggedVerticalLines = flaggedPoints.map((p: any) => ({
      xAxis: p.coord[0],
      lineStyle: {
        color: '#f59e0b',
        width: 1.5,
        type: 'dashed' as const,
      },
      label: { show: false },
      emphasis: {
        lineStyle: {
          color: '#d97706',
          width: 2.5,
        },
      },
    }))

    return {
      title: {
        text: 'High-Resolution 15-Minute Ground Observations (Scenario A Baseline vs Scenario B Quality-Filtered)',
        left: 'left',
        textStyle: {
          fontSize: 13,
          fontWeight: 600,
          color: '#1e293b',
        },
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
        backgroundColor: 'rgba(255, 255, 255, 0.96)',
        borderColor: '#cbd5e1',
        borderWidth: 1,
        textStyle: { color: '#0f172a', fontSize: 12 },
        formatter: (params: any) => {
          if (!params || params.length === 0) return ''
          const dataIndex = params[0].dataIndex
          const item = obs[dataIndex]
          const ts = item.t.replace('T', ' ')
          let html = `<div style="font-weight: 600; margin-bottom: 4px; border-bottom: 1px solid #e2e8f0; padding-bottom: 3px;">${ts} IST</div>`
          html += `<div style="display: flex; justify-content: space-between; gap: 12px; color: #64748b;"><span>Raw Baseline:</span> <strong style="color: #0f172a;">${item.base !== null ? item.base.toFixed(1) + ' µg/m³' : 'Null (Missing)'}</strong></div>`
          html += `<div style="display: flex; justify-content: space-between; gap: 12px; color: #0d9488;"><span>Quality Filtered:</span> <strong style="color: #0f766e;">${item.filt !== null ? item.filt.toFixed(1) + ' µg/m³' : 'Null (Excluded)'}</strong></div>`
          html += `<div style="display: flex; justify-content: space-between; gap: 12px; color: #e11d48;"><span>Ref Standard:</span> <strong>${refLimit.toFixed(1)} µg/m³</strong></div>`
          if (item.flag && item.flag !== 'VALID') {
            html += `<div style="margin-top: 4px; padding: 2px 6px; background: #fff1f2; border: 1px solid #fecdd3; border-radius: 4px; color: #be123c; font-size: 11px;">Flag: ${item.flag}</div>`
          }
          return html
        },
      },
      legend: {
        data: ['Raw Baseline (Scenario A)', 'Quality-Filtered (Scenario B)', 'CPCB Reference Limit'],
        top: 25,
        right: 10,
        textStyle: { fontSize: 11, color: '#475569' },
      },
      grid: {
        top: 75,
        left: 55,
        right: 25,
        bottom: 55,
      },
      dataZoom: [
        {
          type: 'slider',
          start: 0,
          end: 100,
          height: 20,
          bottom: 10,
          borderColor: '#cbd5e1',
          textStyle: { color: '#64748b', fontSize: 10 },
        },
        {
          type: 'inside',
        },
      ],
      xAxis: {
        type: 'category' as const,
        data: timestamps,
        axisLine: { lineStyle: { color: '#cbd5e1' } },
        axisLabel: {
          color: '#64748b',
          fontSize: 10,
          formatter: (val: string) => val.slice(5),
        },
      },
      yAxis: {
        type: 'value' as const,
        name: 'µg/m³',
        nameTextStyle: { color: '#64748b', fontSize: 11 },
        splitLine: { lineStyle: { color: '#f1f5f9' } },
        axisLabel: { color: '#64748b', fontSize: 10 },
      },
      series: [
        {
          name: 'Raw Baseline (Scenario A)',
          type: 'line',
          data: baselineData,
          showSymbol: false,
          lineStyle: { color: '#94a3b8', width: 1.5, type: 'dashed' },
          markLine: {
            silent: false,
            symbol: ['none', 'none'],
            data: flaggedVerticalLines,
          },
          markPoint: {
            data: flaggedPoints,
            symbol: 'circle',
            symbolSize: 8,
            itemStyle: {
              color: '#d97706',
              borderColor: '#ffffff',
              borderWidth: 1.5,
              shadowBlur: 3,
              shadowColor: 'rgba(217, 119, 6, 0.4)',
            },
            label: { show: false },
          },
        },
        {
          name: 'Quality-Filtered (Scenario B)',
          type: 'line',
          data: filteredData,
          showSymbol: false,
          lineStyle: { color: '#0d9488', width: 2 },
        },
        {
          name: 'CPCB Reference Limit',
          type: 'line',
          markLine: {
            silent: true,
            symbol: 'none',
            data: [{ yAxis: refLimit }],
            lineStyle: { color: '#e11d48', width: 1.5, type: 'solid' },
            label: {
              formatter: `Ref Limit: ${refLimit} µg/m³`,
              position: 'insideEndTop',
              color: '#be123c',
              fontSize: 10,
            },
          },
        },
      ],
    }
  }, [detail])

  const flaggedObs = useMemo(() => {
    if (!detail) return []
    return detail.observations_15min.filter(
      (o) => o.flag && o.flag !== 'VALID' && o.flag !== 'VALID_DAILY_DATA'
    )
  }, [detail])

  if (loading) {
    return (
      <div className="py-20 text-center space-y-3">
        <div className="w-8 h-8 border-3 border-teal-600 border-t-transparent rounded-full animate-spin mx-auto" />
        <p className="text-sm text-slate-500 font-medium">
          Loading partitioned evidence dossier for {episodeId}...
        </p>
      </div>
    )
  }

  if (error || !detail) {
    return (
      <div className="p-6 rounded-xl border border-rose-200 bg-rose-50/50 space-y-3 text-center max-w-lg mx-auto my-12">
        <AlertCircle className="w-8 h-8 text-rose-600 mx-auto" />
        <h2 className="text-base font-semibold text-rose-900">Episode Dossier Not Available</h2>
        <p className="text-xs text-rose-700">{error || 'The requested episode was not found in the static export archive.'}</p>
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-600 text-white hover:bg-rose-700 transition-colors shadow-xs"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Return to Review Queue</span>
        </Link>
      </div>
    )
  }

  const { case_metadata: ep } = detail
  const dispBadge = getDispositionBadgeClass(ep.primary_review_disposition)

  return (
    <div className="space-y-6">
      {/* Top Back Navigation Bar */}
      <div className="flex items-center justify-between">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-teal-700 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Review Queue</span>
        </Link>

        <div className="flex items-center gap-2">
          <span className="text-[11px] font-mono text-slate-400">Export Schema v{detail.schema_version}</span>
        </div>
      </div>

      {/* Case Header Card */}
      <div className="p-5 rounded-xl border border-slate-200 bg-white shadow-xs space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold text-slate-900 font-mono tracking-tight">{ep.episode_id}</h1>
              <span
                className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${dispBadge.bg} ${dispBadge.text} ${dispBadge.border}`}
              >
                {ep.primary_review_disposition}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              <strong className="text-slate-800 font-medium">{ep.station_name}</strong> • Station ID:{' '}
              <span className="font-mono text-teal-800">{ep.station_id}</span>
            </p>
          </div>

          {/* Quick Metrics Pills */}
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
              <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-semibold">Pollutant</span>
              <span className="font-bold text-teal-900 font-mono">
                {ep.pollutant_label} ({ep.reference_limit} µg/m³ ref)
              </span>
            </div>

            <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
              <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-semibold">Date Window</span>
              <span className="font-mono text-slate-800 font-medium">
                {formatDateRange(ep.start_date, ep.end_date)} ({ep.duration_days}d)
              </span>
            </div>

            <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
              <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-semibold">Peak Observed</span>
              <span className="font-mono font-bold text-rose-700">{formatConcentration(ep.peak_value)}</span>
            </div>

            <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">
              <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-semibold">Episode Mean</span>
              <span className="font-mono font-bold text-slate-900">{formatConcentration(ep.mean_value)}</span>
            </div>
          </div>
        </div>

        {/* Neutral Analyst Determination & Action Callout */}
        <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/90 text-xs text-slate-700 space-y-1">
          <div className="flex items-center gap-2 font-semibold text-slate-900">
            <ShieldCheck className="w-4 h-4 text-teal-600" />
            <span>Neutral Evidence Determination & Recommended Action</span>
          </div>
          <p className="leading-relaxed text-slate-600">{ep.suggested_analyst_action}</p>
          <div className="text-[11px] text-slate-500 pt-1 border-t border-slate-200/60">
            <strong>Triage Rationale:</strong> {ep.priority_shift_reason}
          </div>
        </div>

        {/* Tab Navigation for Detailed Sections */}
        <div className="flex items-center gap-1 border-b border-slate-200 pt-2 text-xs">
          <button
            onClick={() => setActiveTab('series')}
            className={`flex items-center gap-1.5 px-3 py-2 font-medium border-b-2 transition-all ${
              activeTab === 'series'
                ? 'border-teal-600 text-teal-800'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Clock className="w-3.5 h-3.5" />
            <span>15-Minute Observation Series</span>
          </button>

          <button
            onClick={() => setActiveTab('robustness')}
            className={`flex items-center gap-1.5 px-3 py-2 font-medium border-b-2 transition-all ${
              activeTab === 'robustness'
                ? 'border-teal-600 text-teal-800'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Sliders className="w-3.5 h-3.5" />
            <span>Robustness Matrix (Area C)</span>
          </button>

          <button
            onClick={() => setActiveTab('meteorology')}
            className={`flex items-center gap-1.5 px-3 py-2 font-medium border-b-2 transition-all ${
              activeTab === 'meteorology'
                ? 'border-teal-600 text-teal-800'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <CloudSun className="w-3.5 h-3.5" />
            <span>Meteorological Context (Area D)</span>
          </button>

          <button
            onClick={() => setActiveTab('export')}
            className={`flex items-center gap-1.5 px-3 py-2 font-medium border-b-2 transition-all ${
              activeTab === 'export'
                ? 'border-teal-600 text-teal-800'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Evidence Export (Area E)</span>
          </button>
        </div>
      </div>

      {/* Tab 1: 15-Minute Series View */}
      {activeTab === 'series' && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs">
            <EChartsComponent option={chartOption} style={{ height: '400px', width: '100%' }} />
          </div>

          {/* Documented Sensor Reliability Flagged Intervals Table */}
          {flaggedObs.length > 0 && (
            <div className="p-4 rounded-xl border border-amber-200 bg-white shadow-xs space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 pb-2 border-b border-amber-100">
                <div className="flex items-center gap-2 text-amber-900 font-semibold text-xs">
                  <ShieldAlert className="w-4 h-4 text-amber-600" />
                  <span>Documented Sensor Reliability Events & Flagged Intervals ({flaggedObs.length})</span>
                </div>
                <span className="text-[11px] text-amber-800 font-mono">
                  Scenario A (Baseline) vs Scenario B (Filtered)
                </span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                The sensor reliability audit detected anomalous intervals during this episode timeframe.
                Under Scenario B, these intervals are dropped as invalid measurements (leaving true null gaps).
              </p>
              <div className="overflow-x-auto border border-slate-200 rounded-lg">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-700 font-semibold border-b border-slate-200">
                    <tr>
                      <th className="py-2 px-3">Timestamp (IST)</th>
                      <th className="py-2 px-3">Quality Event Type</th>
                      <th className="py-2 px-3">Scenario A (Baseline)</th>
                      <th className="py-2 px-3">Scenario B (Filtered)</th>
                      <th className="py-2 px-3">Scenario Impact</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                    {flaggedObs.map((obsItem, i) => (
                      <tr key={i} className="hover:bg-amber-50/40">
                        <td className="py-2 px-3 font-medium text-slate-800">{obsItem.t.replace('T', ' ')}</td>
                        <td className="py-2 px-3">
                          <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-900 font-semibold text-[10px]">
                            {obsItem.flag}
                          </span>
                        </td>
                        <td className="py-2 px-3 text-rose-700 font-bold">
                          {obsItem.base !== null ? `${obsItem.base.toFixed(1)} µg/m³` : 'Null'}
                        </td>
                        <td className="py-2 px-3 text-teal-800">
                          {obsItem.filt !== null ? `${obsItem.filt.toFixed(1)} µg/m³` : 'Null (Excluded)'}
                        </td>
                        <td className="py-2 px-3 font-sans text-slate-600">
                          Excluded under Scenario B
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Overlapping Reliability Events Alert if any */}
          {detail.overlapping_events.length > 0 && (
            <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/50 space-y-2">
              <div className="flex items-center gap-2 text-amber-900 font-semibold text-xs">
                <ShieldAlert className="w-4 h-4 text-amber-600" />
                <span>Overlapping Sensor Reliability Audit Events ({detail.overlapping_events.length})</span>
              </div>
              <p className="text-xs text-amber-800 leading-relaxed">
                The sensor hardware audit detected anomalous intervals during this episode timeframe. Inspect the
                Robustness Matrix tab to see how filtering affects the mean concentration and exceedance outcome.
              </p>
              <div className="divide-y divide-amber-200/60 border border-amber-200 rounded-lg bg-white overflow-hidden text-xs">
                {detail.overlapping_events.map((ev, i) => (
                  <div key={i} className="p-2.5 flex items-center justify-between text-[11px]">
                    <span className="font-mono font-medium text-amber-900">{ev.issue_type}</span>
                    <span className="text-slate-600">
                      {ev.start_timestamp_local.slice(0, 16).replace('T', ' ')} to{' '}
                      {ev.end_timestamp_local.slice(0, 16).replace('T', ' ')} ({ev.run_length_hours}h)
                    </span>
                    <span className="text-slate-500 italic">{ev.details}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {flaggedObs.length === 0 && detail.overlapping_events.length === 0 && (
            <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/60 text-xs text-slate-500 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-500 inline-block"></span>
              <span>No sensor reliability events flagged during this candidate episode window. Observations under Scenario A and Scenario B are identical.</span>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Area C Robustness & Sensitivity View */}
      {activeTab === 'robustness' && <RobustnessView detail={detail} />}

      {/* Tab 3: Area D Regional Meteorology Context View */}
      {activeTab === 'meteorology' && <MeteorologyView detail={detail} manifest={manifest} />}

      {/* Tab 4: Area E Evidence Export View */}
      {activeTab === 'export' && <EvidenceExportView detail={detail} />}
    </div>
  )
}
