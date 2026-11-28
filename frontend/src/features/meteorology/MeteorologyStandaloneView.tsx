import React, { useState, useEffect } from 'react'
import type { EpisodeSummaryItem, EpisodeDetail, Manifest } from '@/types'
import { getEpisodeDetail } from '@/lib/data/api'
import { MeteorologyView } from './MeteorologyView'

interface MeteorologyStandaloneViewProps {
  episodes: EpisodeSummaryItem[]
  manifest: Manifest | null
}

export const MeteorologyStandaloneView: React.FC<MeteorologyStandaloneViewProps> = ({
  episodes,
  manifest,
}) => {
  // Key representative meteorological episodes
  const stagNotMet = episodes.find((e) => e.regional_stagnation_not_met_flag)?.episode_id ?? 'EP-site_5413-pm10-20240707-097'
  const lowDisp = episodes.find((e) => e.regional_low_dispersion_flag)?.episode_id ?? 'EP-site_5810-pm10-20240101-116'
  const unavail = episodes.find((e) => e.meteorological_data_unavailable_flag)?.episode_id ?? 'EP-site_5113-pm10-20240102-170'

  const [selectedId, setSelectedId] = useState<string>(stagNotMet)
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
          Area D — Regional Meteorology & Dispersion Investigation
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          Hourly ECMWF ERA5 reanalysis profiles and boundary layer ventilation screens across Mumbai air-basin episodes.
        </p>
      </div>

      {/* Featured Representative Episodes */}
      <div className="space-y-2">
        <label className="text-xs font-semibold text-slate-700 uppercase tracking-wider block">
          Inspect Key Benchmark Episodes:
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <button
            onClick={() => setSelectedId(stagNotMet)}
            className={`p-3 rounded-lg border text-left transition-all shadow-xs ${
              selectedId === stagNotMet
                ? 'border-indigo-500 bg-indigo-50/50 ring-1 ring-indigo-500/20'
                : 'border-slate-200 bg-white hover:bg-slate-50'
            }`}
          >
            <span className="text-[10px] font-bold text-indigo-700 uppercase tracking-wider block">
              1. Stagnation Screen Not Met
            </span>
            <span className="font-mono text-xs font-semibold text-slate-800 block">{stagNotMet}</span>
            <span className="text-[11px] text-slate-500">Active regional ventilation (BLH 688m, WS 4.37 m/s)</span>
          </button>

          <button
            onClick={() => setSelectedId(lowDisp)}
            className={`p-3 rounded-lg border text-left transition-all shadow-xs ${
              selectedId === lowDisp
                ? 'border-purple-500 bg-purple-50/50 ring-1 ring-purple-500/20'
                : 'border-slate-200 bg-white hover:bg-slate-50'
            }`}
          >
            <span className="text-[10px] font-bold text-purple-700 uppercase tracking-wider block">
              2. Stagnant Atmosphere Flag
            </span>
            <span className="font-mono text-xs font-semibold text-slate-800 block">{lowDisp}</span>
            <span className="text-[11px] text-slate-500">Winter shallow boundary layer (BLH &lt;400m, WS &lt;2.2m/s)</span>
          </button>

          <button
            onClick={() => setSelectedId(unavail)}
            className={`p-3 rounded-lg border text-left transition-all shadow-xs ${
              selectedId === unavail
                ? 'border-amber-500 bg-amber-50/50 ring-1 ring-amber-500/20'
                : 'border-slate-200 bg-white hover:bg-slate-50'
            }`}
          >
            <span className="text-[10px] font-bold text-amber-700 uppercase tracking-wider block">
              3. Met Context Unavailable in Ledger
            </span>
            <span className="font-mono text-xs font-semibold text-slate-800 block">{unavail}</span>
            <span className="text-[11px] text-slate-500">ECMWF ERA5 BLH parameter missing; surface wind & temp preserved</span>
          </button>
        </div>
      </div>

      {/* Render Active Episode Meteorology View */}
      {loading ? (
        <div className="py-16 text-center text-slate-400 text-xs">
          Loading meteorological records for {selectedId}...
        </div>
      ) : detail ? (
        <MeteorologyView detail={detail} manifest={manifest} />
      ) : null}
    </div>
  )
}
