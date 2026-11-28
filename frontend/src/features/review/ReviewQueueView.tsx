import React, { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import type { EpisodeSummaryItem, KpiMetrics, Manifest } from '@/types'
import {
  formatConcentration,
  formatDateRange,
  getDispositionBadgeClass,
  getDispersionBadgeClass,
} from '@/lib/utils'
import { exportEpisodesToCsv } from '@/lib/exportCsv'
import { LeafletStationMap } from '@/components/LeafletStationMap'
import {
  Search,
  Filter,
  Download,
  MapPin,
  AlertTriangle,
  Wind,
  CheckCircle2,
  HelpCircle,
  RotateCcw,
  ChevronRight,
  ShieldAlert,
  ArrowUpDown,
} from 'lucide-react'

interface ReviewQueueViewProps {
  episodes: EpisodeSummaryItem[]
  kpiMetrics: KpiMetrics | null
  manifest: Manifest | null
  loading: boolean
}

type SortField = 'episode_id' | 'start_date' | 'duration_days' | 'peak_value' | 'mean_value' | 'station_name'
type SortOrder = 'asc' | 'desc'

export const ReviewQueueView: React.FC<ReviewQueueViewProps> = ({
  episodes,
  kpiMetrics,
  manifest,
  loading,
}) => {
  // Filter States
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedStation, setSelectedStation] = useState<string>('ALL')
  const [selectedPollutant, setSelectedPollutant] = useState<string>('ALL')
  const [selectedDisposition, setSelectedDisposition] = useState<string>('ALL')
  const [selectedYear, setSelectedYear] = useState<string>('ALL')
  const [selectedDuration, setSelectedDuration] = useState<string>('ALL')
  const [selectedFlag, setSelectedFlag] = useState<string>('ALL')

  // Sorting
  const [sortField, setSortField] = useState<SortField>('start_date')
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc')

  // Map & Help Panel Toggle
  const [showMap, setShowMap] = useState(false)
  const [showHelp, setShowHelp] = useState(false)

  // Filtering Logic
  const filteredEpisodes = useMemo(() => {
    return episodes.filter((ep) => {
      // Search
      if (searchQuery) {
        const q = searchQuery.toLowerCase()
        const matchesId = ep.episode_id.toLowerCase().includes(q)
        const matchesStation = ep.station_name.toLowerCase().includes(q) || ep.station_id.toLowerCase().includes(q)
        if (!matchesId && !matchesStation) return false
      }

      // Station
      if (selectedStation !== 'ALL' && ep.station_id !== selectedStation) {
        return false
      }

      // Pollutant
      if (selectedPollutant !== 'ALL' && ep.parameter !== selectedPollutant) {
        return false
      }

      // Disposition
      if (selectedDisposition !== 'ALL') {
        if (selectedDisposition === 'ELEVATED' && !ep.primary_review_disposition.includes('Reference-level')) {
          return false
        }
        if (selectedDisposition === 'SENSITIVE' && !ep.primary_review_disposition.includes('sensitive')) {
          return false
        }
        if (selectedDisposition === 'STAGNATION_NOT_MET' && !ep.primary_review_disposition.includes('stagnation screen not met')) {
          return false
        }
      }

      // Year
      if (selectedYear !== 'ALL') {
        if (!ep.start_date.startsWith(selectedYear)) return false
      }

      // Duration
      if (selectedDuration !== 'ALL') {
        if (selectedDuration === '1' && ep.duration_days !== 1) return false
        if (selectedDuration === '2-4' && (ep.duration_days < 2 || ep.duration_days > 4)) return false
        if (selectedDuration === '5+' && ep.duration_days < 5) return false
      }

      // Secondary Flags
      if (selectedFlag !== 'ALL') {
        if (selectedFlag === 'LOW_DISPERSION' && !ep.regional_low_dispersion_flag) return false
        if (selectedFlag === 'QUALITY_EVENT' && !ep.has_sensor_reliability_event) return false
        if (selectedFlag === 'OUTCOME_CHANGED' && !ep.screening_outcome_changes_flag) return false
        if (selectedFlag === 'MET_UNAVAIL' && !ep.meteorological_data_unavailable_flag) return false
      }

      return true
    })
  }, [
    episodes,
    searchQuery,
    selectedStation,
    selectedPollutant,
    selectedDisposition,
    selectedYear,
    selectedDuration,
    selectedFlag,
  ])

  // Sorted Results
  const sortedEpisodes = useMemo(() => {
    return [...filteredEpisodes].sort((a, b) => {
      let aVal = a[sortField]
      let bVal = b[sortField]

      if (typeof aVal === 'string') {
        return sortOrder === 'asc' ? aVal.localeCompare(bVal as string) : (bVal as string).localeCompare(aVal)
      }
      return sortOrder === 'asc' ? (aVal as number) - (bVal as number) : (bVal as number) - (aVal as number)
    })
  }, [filteredEpisodes, sortField, sortOrder])

  const toggleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortOrder('desc')
    }
  }

  const handleResetFilters = () => {
    setSearchQuery('')
    setSelectedStation('ALL')
    setSelectedPollutant('ALL')
    setSelectedDisposition('ALL')
    setSelectedYear('ALL')
    setSelectedDuration('ALL')
    setSelectedFlag('ALL')
  }

  const isFiltered =
    searchQuery !== '' ||
    selectedStation !== 'ALL' ||
    selectedPollutant !== 'ALL' ||
    selectedDisposition !== 'ALL' ||
    selectedYear !== 'ALL' ||
    selectedDuration !== 'ALL' ||
    selectedFlag !== 'ALL'

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
            Area A — Candidate Pollution Episode Review Queue
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Quality-aware triage and dual-scenario sensitivity assessment across 3 continuous CAAQMS stations (2024–2025).
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowMap(!showMap)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors shadow-2xs ${
              showMap
                ? 'bg-teal-50 text-teal-800 border-teal-300'
                : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
            }`}
          >
            <MapPin className="w-3.5 h-3.5 text-teal-600" />
            <span>{showMap ? 'Hide Map' : 'Station Map'}</span>
          </button>

          <button
            onClick={() => setShowHelp(!showHelp)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors shadow-2xs ${
              showHelp
                ? 'bg-indigo-50 text-indigo-800 border-indigo-300'
                : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
            }`}
          >
            <HelpCircle className="w-3.5 h-3.5 text-indigo-600" />
            <span>Dispositions Help</span>
          </button>

          <button
            onClick={() => exportEpisodesToCsv(sortedEpisodes)}
            disabled={sortedEpisodes.length === 0}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-teal-700 text-white hover:bg-teal-800 transition-colors shadow-xs disabled:opacity-50"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV ({sortedEpisodes.length})</span>
          </button>
        </div>
      </div>

      {/* KPI Cards (Sourced from kpi_metrics.json) */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5">
        <div className="p-3.5 rounded-xl border border-slate-200/90 bg-white shadow-xs">
          <div className="flex items-center justify-between text-slate-500 text-xs mb-1">
            <span>Candidate Episodes</span>
            <CheckCircle2 className="w-4 h-4 text-teal-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 tracking-tight">
            {kpiMetrics?.total_candidate_episodes_assembled ?? 198}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">Satisfied ≥75% daily completeness</p>
        </div>

        <div className="p-3.5 rounded-xl border border-rose-200/90 bg-rose-50/40 shadow-xs">
          <div className="flex items-center justify-between text-rose-800 text-xs mb-1">
            <span>Elevated (Both Scenarios)</span>
            <AlertTriangle className="w-4 h-4 text-rose-600" />
          </div>
          <div className="text-2xl font-bold text-rose-900 tracking-tight">
            {kpiMetrics?.primary_review_disposition_distribution.elevated_both_scenarios ?? 193}
          </div>
          <p className="text-[11px] text-rose-700 mt-0.5">Robust finding across quality filter</p>
        </div>

        <div className="p-3.5 rounded-xl border border-amber-200/90 bg-amber-50/40 shadow-xs">
          <div className="flex items-center justify-between text-amber-800 text-xs mb-1">
            <span>Quality-Sensitive</span>
            <ShieldAlert className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-amber-900 tracking-tight">
            {kpiMetrics?.primary_review_disposition_distribution.sensitive_to_flagged_measurements ?? 4}
          </div>
          <p className="text-[11px] text-amber-700 mt-0.5">Overlaps sensor audit event (1 changes)</p>
        </div>

        <div className="p-3.5 rounded-xl border border-indigo-200/90 bg-indigo-50/40 shadow-xs">
          <div className="flex items-center justify-between text-indigo-800 text-xs mb-1">
            <span>Stagnation Screen Not Met</span>
            <Wind className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold text-indigo-900 tracking-tight">
            {kpiMetrics?.primary_review_disposition_distribution.stagnation_screen_not_met ?? 1}
          </div>
          <p className="text-[11px] text-indigo-700 mt-0.5">Ventilated atmosphere (BLH &gt;600m)</p>
        </div>

        <div className="p-3.5 rounded-xl border border-purple-200/90 bg-purple-50/40 shadow-xs col-span-2 sm:col-span-1">
          <div className="flex items-center justify-between text-purple-800 text-xs mb-1">
            <span>Regional Low Dispersion</span>
            <Wind className="w-4 h-4 text-purple-600" />
          </div>
          <div className="text-2xl font-bold text-purple-900 tracking-tight">
            {kpiMetrics?.secondary_evidence_context_flag_distribution.regional_low_dispersion_indicators_available ?? 55}
          </div>
          <p className="text-[11px] text-purple-700 mt-0.5">BLH &lt;400m and WS &lt;2.2m/s</p>
        </div>
      </div>

      {/* Collapsible Leaflet Station Map */}
      {showMap && (
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
              Geospatial Station & ERA5 Grid Footprint
            </span>
            <span className="text-[11px] text-slate-500">
              Native grid resolution: 0.25° (~31 km) encompassing all 3 monitoring stations
            </span>
          </div>
          <LeafletStationMap manifest={manifest} className="h-72" />
        </div>
      )}

      {/* Collapsible Help Panel */}
      {showHelp && (
        <div className="p-4 rounded-xl border border-indigo-200 bg-indigo-50/50 space-y-3 text-xs text-indigo-950">
          <div className="flex items-center gap-2 font-semibold text-indigo-900 text-sm">
            <HelpCircle className="w-4 h-4 text-indigo-700" />
            <span>Understanding Review Dispositions & Triage Classifications</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div className="p-3 bg-white/80 rounded-lg border border-indigo-100">
              <span className="font-semibold text-rose-900 block mb-1">
                Elevated under both tested scenarios (193 cases)
              </span>
              <p className="text-slate-600 leading-relaxed text-[11px]">
                Daily concentrations remain above CPCB screening thresholds under both Scenario A (unfiltered) and
                Scenario B (quality-filtered). The elevated finding is mathematically robust to identified sensor issues.
              </p>
            </div>
            <div className="p-3 bg-white/80 rounded-lg border border-indigo-100">
              <span className="font-semibold text-amber-900 block mb-1">
                Screening result sensitive to flagged measurements (4 cases)
              </span>
              <p className="text-slate-600 leading-relaxed text-[11px]">
                The candidate episode overlaps documented sensor anomalies (saturation, flatlining, optical drift). In 1
                case (`EP-site_5413-pm10-20240603-095`), filtering the saturation removes the threshold exceedance.
              </p>
            </div>
            <div className="p-3 bg-white/80 rounded-lg border border-indigo-100">
              <span className="font-semibold text-indigo-900 block mb-1">
                Further investigation required (regional stagnation screen not met) (1 case)
              </span>
              <p className="text-slate-600 leading-relaxed text-[11px]">
                The episode occurred during active regional ventilation (BLH 688m, WS 4.37 m/s). Because regional
                trapping was absent, localized plume dynamics, wind-blown dust, or instrument drift require further study.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Filter Toolbar */}
      <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs space-y-3">
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          {/* Search Box */}
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search by episode ID (e.g. EP-site_5413...) or station name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-4 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-600 transition-all placeholder:text-slate-400"
            />
          </div>

          {/* Reset Filters */}
          {isFiltered && (
            <button
              onClick={handleResetFilters}
              className="flex items-center justify-center gap-1.5 px-3 py-2 text-xs font-medium text-slate-600 hover:text-slate-900 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Clear Filters</span>
            </button>
          )}
        </div>

        {/* Dropdown Filters */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
          {/* Station */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Station</label>
            <select
              value={selectedStation}
              onChange={(e) => setSelectedStation(e.target.value)}
              className="w-full py-1.5 px-2.5 rounded-md border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              <option value="ALL">All Stations (3)</option>
              <option value="site_5810">Bandra Kurla Complex (BKC)</option>
              <option value="site_5113">Borivali East</option>
              <option value="site_5413">Mulund West</option>
            </select>
          </div>

          {/* Pollutant */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Pollutant</label>
            <select
              value={selectedPollutant}
              onChange={(e) => setSelectedPollutant(e.target.value)}
              className="w-full py-1.5 px-2.5 rounded-md border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              <option value="ALL">All Pollutants</option>
              <option value="pm25_ug_m3">PM2.5 (60 µg/m³ ref)</option>
              <option value="pm10_ug_m3">PM10 (100 µg/m³ ref)</option>
            </select>
          </div>

          {/* Disposition */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Primary Disposition</label>
            <select
              value={selectedDisposition}
              onChange={(e) => setSelectedDisposition(e.target.value)}
              className="w-full py-1.5 px-2.5 rounded-md border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              <option value="ALL">All Dispositions</option>
              <option value="ELEVATED">Elevated Both Scenarios (193)</option>
              <option value="SENSITIVE">Sensitive to Flags (4)</option>
              <option value="STAGNATION_NOT_MET">Stagnation Not Met (1)</option>
            </select>
          </div>

          {/* Secondary Flags */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Evidence Flag</label>
            <select
              value={selectedFlag}
              onChange={(e) => setSelectedFlag(e.target.value)}
              className="w-full py-1.5 px-2.5 rounded-md border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              <option value="ALL">All Quality Flags</option>
              <option value="LOW_DISPERSION">Regional Low Dispersion (55)</option>
              <option value="QUALITY_EVENT">Overlaps Quality Event (4)</option>
              <option value="OUTCOME_CHANGED">Screening Outcome Changed (1)</option>
              <option value="MET_UNAVAIL">Met Context Unavailable (61)</option>
            </select>
          </div>

          {/* Year */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Calendar Year</label>
            <select
              value={selectedYear}
              onChange={(e) => setSelectedYear(e.target.value)}
              className="w-full py-1.5 px-2.5 rounded-md border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              <option value="ALL">2024 & 2025</option>
              <option value="2024">Year 2024</option>
              <option value="2025">Year 2025</option>
            </select>
          </div>

          {/* Duration */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Episode Duration</label>
            <select
              value={selectedDuration}
              onChange={(e) => setSelectedDuration(e.target.value)}
              className="w-full py-1.5 px-2.5 rounded-md border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              <option value="ALL">All Durations</option>
              <option value="1">1 Day</option>
              <option value="2-4">2 – 4 Days</option>
              <option value="5+">5+ Days (Sustained)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Results Count & Current Filter Bar */}
      <div className="flex items-center justify-between text-xs text-slate-500 px-1">
        <div>
          Showing <strong className="text-slate-800 font-semibold">{sortedEpisodes.length}</strong> of{' '}
          {episodes.length} candidate episodes
        </div>
        <div className="text-[11px]">
          Click any row or ID to open high-resolution 15-minute observations & dossier
        </div>
      </div>

      {/* Main Review Queue Table */}
      <div className="border border-slate-200 rounded-xl overflow-hidden bg-white shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50/80 text-slate-700 border-b border-slate-200 font-semibold">
              <tr>
                <th
                  onClick={() => toggleSort('episode_id')}
                  className="py-3 px-3.5 cursor-pointer hover:bg-slate-100 transition-colors whitespace-nowrap"
                >
                  <div className="flex items-center gap-1">
                    <span>Episode ID</span>
                    <ArrowUpDown className="w-3 h-3 text-slate-400" />
                  </div>
                </th>
                <th
                  onClick={() => toggleSort('station_name')}
                  className="py-3 px-3 cursor-pointer hover:bg-slate-100 transition-colors whitespace-nowrap"
                >
                  <div className="flex items-center gap-1">
                    <span>Station</span>
                    <ArrowUpDown className="w-3 h-3 text-slate-400" />
                  </div>
                </th>
                <th className="py-3 px-2.5 whitespace-nowrap">Pollutant</th>
                <th
                  onClick={() => toggleSort('start_date')}
                  className="py-3 px-3 cursor-pointer hover:bg-slate-100 transition-colors whitespace-nowrap"
                >
                  <div className="flex items-center gap-1">
                    <span>Date Window</span>
                    <ArrowUpDown className="w-3 h-3 text-slate-400" />
                  </div>
                </th>
                <th
                  onClick={() => toggleSort('duration_days')}
                  className="py-3 px-2.5 cursor-pointer hover:bg-slate-100 transition-colors text-right whitespace-nowrap"
                >
                  <div className="flex items-center justify-end gap-1">
                    <span>Days</span>
                    <ArrowUpDown className="w-3 h-3 text-slate-400" />
                  </div>
                </th>
                <th
                  onClick={() => toggleSort('peak_value')}
                  className="py-3 px-3 cursor-pointer hover:bg-slate-100 transition-colors text-right whitespace-nowrap"
                >
                  <div className="flex items-center justify-end gap-1">
                    <span>Peak</span>
                    <ArrowUpDown className="w-3 h-3 text-slate-400" />
                  </div>
                </th>
                <th
                  onClick={() => toggleSort('mean_value')}
                  className="py-3 px-3 cursor-pointer hover:bg-slate-100 transition-colors text-right whitespace-nowrap"
                >
                  <div className="flex items-center justify-end gap-1">
                    <span>Mean</span>
                    <ArrowUpDown className="w-3 h-3 text-slate-400" />
                  </div>
                </th>
                <th className="py-3 px-3 whitespace-nowrap">Primary Review Disposition</th>
                <th className="py-3 px-3 whitespace-nowrap">Regional Dispersion</th>
                <th className="py-3 px-3 text-center whitespace-nowrap">Action</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-100 font-sans">
              {loading ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-slate-400">
                    Loading candidate episodes from analytical engine...
                  </td>
                </tr>
              ) : sortedEpisodes.length === 0 ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center">
                    <div className="max-w-md mx-auto space-y-2">
                      <Filter className="w-8 h-8 text-slate-300 mx-auto" />
                      <p className="font-semibold text-slate-700">No episodes matched your filter criteria</p>
                      <p className="text-xs text-slate-400">
                        Try resetting or loosening filters to inspect other episodes in the 2024–2025 archive.
                      </p>
                      <button
                        onClick={handleResetFilters}
                        className="mt-2 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-teal-700 text-white hover:bg-teal-800 transition-colors"
                      >
                        Reset All Filters
                      </button>
                    </div>
                  </td>
                </tr>
              ) : (
                sortedEpisodes.map((ep) => {
                  const dispBadge = getDispositionBadgeClass(ep.primary_review_disposition)
                  const metBadge = getDispersionBadgeClass(ep.dispersion_classification)

                  return (
                    <tr
                      key={ep.episode_id}
                      className="hover:bg-slate-50/80 transition-colors group text-slate-700"
                    >
                      {/* Episode ID */}
                      <td className="py-2.5 px-3.5 font-mono text-[11px] font-medium text-teal-800 whitespace-nowrap">
                        <Link
                          to={`/episodes/${ep.episode_id}`}
                          className="hover:underline flex items-center gap-1 text-teal-700 hover:text-teal-900"
                        >
                          {ep.episode_id}
                        </Link>
                      </td>

                      {/* Station */}
                      <td className="py-2.5 px-3 font-medium text-slate-800 whitespace-nowrap">
                        {ep.station_name.split(',')[0]}
                      </td>

                      {/* Pollutant */}
                      <td className="py-2.5 px-2.5 whitespace-nowrap">
                        <span
                          className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-semibold font-mono ${
                            ep.parameter === 'pm25_ug_m3'
                              ? 'bg-sky-50 text-sky-800 border border-sky-200'
                              : 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                          }`}
                        >
                          {ep.pollutant_label}
                        </span>
                      </td>

                      {/* Date Window */}
                      <td className="py-2.5 px-3 text-slate-600 font-mono text-[11px] whitespace-nowrap">
                        {formatDateRange(ep.start_date, ep.end_date)}
                      </td>

                      {/* Duration */}
                      <td className="py-2.5 px-2.5 text-right font-medium text-slate-700">
                        {ep.duration_days}
                      </td>

                      {/* Peak Concentration */}
                      <td className="py-2.5 px-3 text-right font-mono font-medium text-slate-900">
                        {formatConcentration(ep.peak_value, '')}
                      </td>

                      {/* Mean Concentration */}
                      <td className="py-2.5 px-3 text-right font-mono text-slate-700">
                        {formatConcentration(ep.mean_value, '')}
                      </td>

                      {/* Disposition Badge */}
                      <td className="py-2.5 px-3 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium border ${dispBadge.bg} ${dispBadge.text} ${dispBadge.border}`}
                          title={ep.priority_shift_reason}
                        >
                          {ep.primary_review_disposition.includes('Reference-level')
                            ? 'Elevated (Both Scenarios)'
                            : ep.primary_review_disposition.includes('sensitive')
                            ? 'Sensitive to Flags'
                            : 'Stagnation Not Met'}
                        </span>
                      </td>

                      {/* Dispersion Badge */}
                      <td className="py-2.5 px-3 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-medium border ${metBadge.bg} ${metBadge.text} ${metBadge.border}`}
                          title={metBadge.label}
                        >
                          {metBadge.label.split(' ')[0]}
                        </span>
                      </td>

                      {/* Action Link */}
                      <td className="py-2.5 px-3 text-center whitespace-nowrap">
                        <Link
                          to={`/episodes/${ep.episode_id}`}
                          className="inline-flex items-center gap-1 text-[11px] font-medium text-teal-700 hover:text-teal-900 hover:underline"
                        >
                          <span>Review</span>
                          <ChevronRight className="w-3.5 h-3.5" />
                        </Link>
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
