import React, { useEffect, useState } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import type { Manifest, KpiMetrics, EpisodeSummaryItem } from '@/types'
import { getManifest, getKpiMetrics, getEpisodesSummary } from '@/lib/data/api'

// Components
import { Header } from '@/components/Header'
import { Footer } from '@/components/Footer'

// Features
import { ReviewQueueView } from '@/features/review/ReviewQueueView'
import { EpisodeDetailView } from '@/features/episodes/EpisodeDetailView'
import { RobustnessStandaloneView } from '@/features/robustness/RobustnessStandaloneView'
import { MeteorologyStandaloneView } from '@/features/meteorology/MeteorologyStandaloneView'
import { EvidenceStandaloneView } from '@/features/evidence/EvidenceStandaloneView'
import { CompletenessInspectorView } from '@/features/completeness/CompletenessInspectorView'

export const App: React.FC = () => {
  const [manifest, setManifest] = useState<Manifest | null>(null)
  const [kpiMetrics, setKpiMetrics] = useState<KpiMetrics | null>(null)
  const [episodes, setEpisodes] = useState<EpisodeSummaryItem[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([getManifest(), getKpiMetrics(), getEpisodesSummary()])
      .then(([m, k, eps]) => {
        setManifest(m)
        setKpiMetrics(k)
        setEpisodes(eps)
        setLoading(false)
      })
      .catch((err) => {
        console.error('Initial data load failed:', err)
        setError(err.message || 'Failed to initialize Mumbai AirWatch static assets.')
        setLoading(false)
      })
  }, [])

  if (error) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <div className="bg-white p-6 rounded-xl border border-rose-200 shadow-sm max-w-md w-full space-y-3 text-center">
          <div className="w-10 h-10 rounded-full bg-rose-50 text-rose-600 flex items-center justify-center mx-auto">
            !
          </div>
          <h2 className="text-base font-bold text-slate-900">Application Initialization Error</h2>
          <p className="text-xs text-rose-700">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 rounded-lg bg-teal-700 text-white text-xs font-medium hover:bg-teal-800 transition-colors shadow-xs"
          >
            Reload Application
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <Header manifest={manifest} />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <Routes>
          <Route
            path="/"
            element={
              <ReviewQueueView
                episodes={episodes}
                kpiMetrics={kpiMetrics}
                manifest={manifest}
                loading={loading}
              />
            }
          />
          <Route path="/review" element={<Navigate to="/" replace />} />
          <Route path="/episodes/:episodeId" element={<EpisodeDetailView manifest={manifest} />} />
          <Route
            path="/robustness"
            element={<RobustnessStandaloneView episodes={episodes} />}
          />
          <Route
            path="/meteorology"
            element={<MeteorologyStandaloneView episodes={episodes} manifest={manifest} />}
          />
          <Route path="/evidence" element={<EvidenceStandaloneView episodes={episodes} />} />
          <Route path="/completeness" element={<CompletenessInspectorView />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      <Footer />
    </div>
  )
}

export default App
