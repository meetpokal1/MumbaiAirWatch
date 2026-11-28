import React, { useState, useEffect } from 'react'
import type { EpisodeSummaryItem, EpisodeDetail } from '@/types'
import { getEpisodeDetail } from '@/lib/data/api'
import { EvidenceExportView } from './EvidenceExportView'

interface EvidenceStandaloneViewProps {
  episodes: EpisodeSummaryItem[]
}

export const EvidenceStandaloneView: React.FC<EvidenceStandaloneViewProps> = ({ episodes }) => {
  const defaultId = episodes[0]?.episode_id ?? 'EP-site_5810-pm10-20240101-116'
  const [selectedId, setSelectedId] = useState<string>(defaultId)
  const [detail, setDetail] = useState<EpisodeDetail | null>(null)
  const [loading, setLoading] = useState<boolean>(true)

  useEffect(() => {
    if (!selectedId) return
    setLoading(true)
    getEpisodeDetail(selectedId)
      .then((d) => {
        setDetail(d)
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [selectedId])

  return (
    <div className="space-y-6">
      <div className="pb-2 border-b border-slate-200">
        <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
          Area E — Canonical Evidence Dossier & Audit Exports
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          Download and inspect precomputed Python-generated markdown dossiers and partitioned JSON evidence assets.
        </p>
      </div>

      {/* Episode Selector Dropdown */}
      <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs max-w-xl space-y-2">
        <label className="text-xs font-semibold text-slate-700 block">Select Episode to Export Dossier:</label>
        <select
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          className="w-full py-2 px-3 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-mono focus:outline-none focus:ring-1 focus:ring-teal-600"
        >
          {episodes.map((ep) => (
            <option key={ep.episode_id} value={ep.episode_id}>
              {ep.episode_id} — {ep.station_name.split(',')[0]} ({ep.pollutant_label}, {ep.start_date})
            </option>
          ))}
        </select>
      </div>

      {/* Render Active Episode Evidence Export View */}
      {loading ? (
        <div className="py-16 text-center text-slate-400 text-xs">
          Loading pre-compiled dossier for {selectedId}...
        </div>
      ) : detail ? (
        <EvidenceExportView detail={detail} />
      ) : null}
    </div>
  )
}
