import React, { useState, useEffect, useMemo } from 'react'
import type { DailyCompletenessDataset, ParameterType } from '@/types'
import { getDailyCompleteness } from '@/lib/data/api'
import {
  Calendar,
  ShieldAlert,
  CheckCircle2,
  AlertCircle,
  Info,
} from 'lucide-react'

export const CompletenessInspectorView: React.FC = () => {
  const [dataset, setDataset] = useState<DailyCompletenessDataset | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  // Filters
  const [selectedStation, setSelectedStation] = useState<string>('site_5810')
  const [selectedParam, setSelectedParam] = useState<ParameterType>('pm25_ug_m3')
  const [selectedDate, setSelectedDate] = useState<string>('2024-01-01')

  useEffect(() => {
    setLoading(true)
    getDailyCompleteness()
      .then((data) => {
        setDataset(data)
        setLoading(false)
      })
      .catch((err) => {
        setError(err.message || 'Failed to load daily completeness dataset.')
        setLoading(false)
      })
  }, [])

  // Station info mapping
  const stationNames: Record<string, string> = {
    site_5810: 'Bandra Kurla Complex (BKC) - MPCB',
    site_5113: 'Borivali East - MPCB',
    site_5413: 'Mulund West - MPCB',
  }

  // Active Station Parameter Object
  const currentStat = useMemo(() => {
    if (!dataset) return null
    return dataset.stations[selectedStation]?.[selectedParam] ?? null
  }, [dataset, selectedStation, selectedParam])

  // Active Day Object
  const activeDay = useMemo(() => {
    if (!currentStat) return null
    return currentStat.days[selectedDate] ?? null
  }, [currentStat, selectedDate])

  // Helper to format slot index i to HH:MM IST
  const formatSlotTime = (slotIndex: number): string => {
    const totalMinutes = slotIndex * 15
    const hours = Math.floor(totalMinutes / 60)
    const minutes = totalMinutes % 60
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')} IST`
  }

  if (loading) {
    return (
      <div className="py-20 text-center space-y-3">
        <div className="w-8 h-8 border-3 border-teal-600 border-t-transparent rounded-full animate-spin mx-auto" />
        <p className="text-sm text-slate-500 font-medium">
          Loading 2-year 96-slot daily completeness dataset...
        </p>
      </div>
    )
  }

  if (error || !dataset) {
    return (
      <div className="p-6 rounded-xl border border-rose-200 bg-rose-50/50 space-y-3 text-center max-w-lg mx-auto my-12">
        <AlertCircle className="w-8 h-8 text-rose-600 mx-auto" />
        <h2 className="text-base font-semibold text-rose-900">Dataset Loading Error</h2>
        <p className="text-xs text-rose-700">{error || 'Unable to retrieve completeness data.'}</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="pb-2 border-b border-slate-200">
        <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
          Area F — Daily Completeness & Screening Inspector
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          96-interval intraday temporal resolution auditing and project-defined 75% completeness screen verification.
        </p>
      </div>

      {/* Contract & Regulatory Distinction Notice */}
      <div className="p-4 rounded-xl border border-teal-200 bg-teal-50/40 text-xs text-teal-950 space-y-2">
        <div className="flex items-center gap-2 font-semibold text-teal-900">
          <Info className="w-4 h-4 text-teal-700" />
          <span>Project-Defined Daily Completeness Screening Rule:</span>
        </div>
        <p className="text-teal-900 text-sm font-semibold">
          &ldquo;Project-defined daily completeness screen: at least 72 of 96 expected 15-minute readings (75%).&rdquo;
        </p>
        <p className="leading-relaxed text-[11px] text-teal-800">
          <strong>Important Regulatory Distinction:</strong> Passing this project-defined data-engineering screen
          confirms sample adequacy for retrospective research triage; it must <em>never</em> be interpreted or labeled
          as official CPCB regulatory compliance or formal statutory certification.
        </p>
      </div>

      {/* Aggregate Diagnostics & Reconciled 442 Count */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
        <div className="p-3.5 rounded-xl border border-slate-200 bg-white shadow-xs">
          <span className="text-[11px] font-medium text-slate-500 block mb-1">Total Calendar Days Analyzed</span>
          <span className="text-2xl font-bold text-slate-900 font-mono tracking-tight">731</span>
          <p className="text-[11px] text-slate-400 mt-0.5">Jan 1, 2024 to Dec 31, 2025 (Leap Year)</p>
        </div>

        <div className="p-3.5 rounded-xl border border-teal-200/80 bg-teal-50/30 shadow-xs">
          <span className="text-[11px] font-medium text-teal-800 block mb-1">
            Current Station-Pollutant Screen Passed
          </span>
          <span className="text-2xl font-bold text-teal-900 font-mono tracking-tight">
            {currentStat?.screen_passed_days} <span className="text-xs font-normal text-teal-700">/ 731 days</span>
          </span>
          <p className="text-[11px] text-teal-700 mt-0.5">
            {currentStat ? ((currentStat.screen_passed_days / 731) * 100).toFixed(1) : 0}% passing ≥72 slots
          </p>
        </div>

        <div className="p-3.5 rounded-xl border border-amber-200/80 bg-amber-50/30 shadow-xs">
          <span className="text-[11px] font-medium text-amber-800 block mb-1">
            Upstream Quarantined Station-Days
          </span>
          <span className="text-2xl font-bold text-amber-900 font-mono tracking-tight">442</span>
          <p className="text-[11px] text-amber-700 mt-0.5">
            Failed &lt;72 slot threshold across corpus (excluded from candidate episode triage)
          </p>
        </div>
      </div>

      {/* Inspection Control Toolbar */}
      <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          {/* Station */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Monitoring Station</label>
            <select
              value={selectedStation}
              onChange={(e) => setSelectedStation(e.target.value)}
              className="w-full py-2 px-3 rounded-lg border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600 font-medium"
            >
              <option value="site_5810">Bandra Kurla Complex (BKC) - site_5810</option>
              <option value="site_5113">Borivali East - site_5113</option>
              <option value="site_5413">Mulund West - site_5413</option>
            </select>
          </div>

          {/* Pollutant */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Monitored Pollutant</label>
            <select
              value={selectedParam}
              onChange={(e) => setSelectedParam(e.target.value as ParameterType)}
              className="w-full py-2 px-3 rounded-lg border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600 font-medium"
            >
              <option value="pm25_ug_m3">PM2.5 (Fine Particulate Matter)</option>
              <option value="pm10_ug_m3">PM10 (Respirable Suspended Particulate)</option>
            </select>
          </div>

          {/* Date Selector */}
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Observation Date (2024–2025)</label>
            <input
              type="date"
              min="2024-01-01"
              max="2025-12-31"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="w-full py-1.5 px-3 rounded-lg border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-teal-600 font-mono text-xs"
            />
          </div>
        </div>
      </div>

      {/* Active Day Inspection Ribbon */}
      <div className="p-5 rounded-xl border border-slate-200 bg-white shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-3 border-b border-slate-100">
          <div>
            <div className="flex items-center gap-2">
              <Calendar className="w-4 h-4 text-teal-600" />
              <h2 className="text-base font-bold text-slate-900 font-mono">{selectedDate}</h2>
              <span className="text-xs text-slate-500">({stationNames[selectedStation]})</span>
            </div>
          </div>

          {/* Status Badge */}
          {activeDay && (
            <div className="flex items-center gap-2">
              <span
                className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold ${
                  activeDay.passes
                    ? 'bg-emerald-50 text-emerald-800 border border-emerald-300'
                    : 'bg-amber-50 text-amber-800 border border-amber-300'
                }`}
              >
                {activeDay.passes ? (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                    <span>Passed Daily Screen (≥75%)</span>
                  </>
                ) : (
                  <>
                    <ShieldAlert className="w-3.5 h-3.5 text-amber-600" />
                    <span>Quarantined Station-Day (&lt;75%)</span>
                  </>
                )}
              </span>
            </div>
          )}
        </div>

        {activeDay ? (
          <div className="space-y-4">
            {/* Quick Metrics */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span className="text-[10px] text-slate-400 font-semibold uppercase block">Valid Readings</span>
                <span className="text-lg font-bold font-mono text-slate-900">{activeDay.valid}</span>
                <span className="text-slate-400 font-mono text-[11px]"> / 96 expected</span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span className="text-[10px] text-slate-400 font-semibold uppercase block">Completeness Rate</span>
                <span className="text-lg font-bold font-mono text-slate-900">{activeDay.pct.toFixed(1)}%</span>
                <span className="text-slate-400 text-[11px]"> (req: ≥75.0%)</span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span className="text-[10px] text-slate-400 font-semibold uppercase block">Missing Intervals</span>
                <span className="text-lg font-bold font-mono text-rose-700">{96 - activeDay.valid}</span>
                <span className="text-slate-400 text-[11px]"> (unrecorded/null)</span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span className="text-[10px] text-slate-400 font-semibold uppercase block">Triage Status</span>
                <span className="text-xs font-semibold block mt-1 text-slate-800">
                  {activeDay.passes ? 'Eligible for Episodes' : 'Excluded Upstream'}
                </span>
              </div>
            </div>

            {/* 96-Slot Visual Interval Ribbon */}
            <div className="space-y-2 pt-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-700">96-Slot Intraday Sampling Barcode (00:00 to 23:45 IST)</span>
                <div className="flex items-center gap-3 text-[11px]">
                  <span className="flex items-center gap-1">
                    <span className="w-2.5 h-2.5 rounded-2xs bg-teal-600 inline-block"></span> Valid Reading ({activeDay.valid})
                  </span>
                  <span className="flex items-center gap-1">
                    <span className="w-2.5 h-2.5 rounded-2xs bg-rose-200 border border-rose-300 inline-block"></span> Missing ({96 - activeDay.valid})
                  </span>
                </div>
              </div>

              {/* 96 Slot Grid/Bar */}
              <div className="grid grid-cols-24 sm:grid-cols-48 md:grid-cols-96 gap-[2px] p-2.5 bg-slate-100 rounded-lg border border-slate-200">
                {activeDay.mask.split('').map((slot, index) => {
                  const isValid = slot === '1'
                  const slotTime = formatSlotTime(index)
                  return (
                    <div
                      key={index}
                      className={`h-7 rounded-2xs transition-transform hover:scale-125 cursor-pointer relative group ${
                        isValid ? 'bg-teal-600 hover:bg-teal-500' : 'bg-rose-200 hover:bg-rose-300 border border-rose-300'
                      }`}
                      title={`Slot ${index + 1}/96 • ${slotTime} • ${isValid ? 'Valid Reading' : 'Missing / Invalid'}`}
                    />
                  )
                })}
              </div>

              {/* Timeline Hour Markers */}
              <div className="flex justify-between text-[10px] text-slate-400 font-mono px-1">
                <span>00:00</span>
                <span>04:00</span>
                <span>08:00</span>
                <span>12:00</span>
                <span>16:00</span>
                <span>20:00</span>
                <span>23:45</span>
              </div>
            </div>

            {/* Quarantined Station-Day Explanation if day failed */}
            {!activeDay.passes && (
              <div className="p-3.5 rounded-lg border border-amber-200 bg-amber-50/70 text-xs text-amber-950 space-y-1">
                <div className="flex items-center gap-2 font-semibold text-amber-900">
                  <ShieldAlert className="w-4 h-4 text-amber-600" />
                  <span>Quarantined Station-Day Diagnostic Policy</span>
                </div>
                <p className="leading-relaxed text-amber-800">
                  This station-day recorded only {activeDay.valid} of 96 expected readings ({activeDay.pct.toFixed(1)}%),
                  failing the 75% threshold. Under the canonical ingestion and aggregation pipeline, this day was
                  excluded from candidate episode aggregation to prevent diurnal sampling bias (e.g., night-only readings
                  skewing daily averages).
                </p>
              </div>
            )}
          </div>
        ) : (
          <div className="py-8 text-center text-slate-400 text-xs">
            No completeness records found for {selectedDate}.
          </div>
        )}
      </div>
    </div>
  )
}
