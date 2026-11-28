import React, { useMemo } from 'react'
import type { EpisodeDetail, Manifest } from '@/types'
import { EChartsComponent } from '@/components/EChartsComponent'
import {
  CloudSun,
  Wind,
  Layers,
  Thermometer,
  AlertCircle,
  MapPin,
} from 'lucide-react'

interface MeteorologyViewProps {
  detail: EpisodeDetail
  manifest?: Manifest | null
}

export const MeteorologyView: React.FC<MeteorologyViewProps> = ({ detail }) => {
  const { case_metadata: ep, era5_summary: era5, meteorology_hourly: hourly, has_meteorology } = detail

  const isMetUnavailableInLedger = ep.meteorological_data_unavailable_flag

  // Diagnostic screening threshold checks
  const isStagnantBLH = era5?.min_blh !== null && era5?.min_blh !== undefined && era5.min_blh < 400.0
  const isCalmWind = era5?.min_ws !== null && era5?.min_ws !== undefined && era5.min_ws < 2.2

  // ECharts Option for Hourly ERA5 Reanalysis
  const chartOption = useMemo(() => {
    if (!hourly || hourly.length === 0) return {}

    const timestamps = hourly.map((h) => h.t.slice(5).replace('T', ' '))
    const blhData = hourly.map((h) => h.blh)
    const wsData = hourly.map((h) => h.ws)
    const ventData = hourly.map((h) => h.vent)

    return {
      title: {
        text: 'Regional Atmospheric Mixing & Dispersion Profile (Hourly ECMWF ERA5)',
        left: 'left',
        textStyle: { fontSize: 13, fontWeight: 600, color: '#1e293b' },
      },
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(255, 255, 255, 0.96)',
        borderColor: '#cbd5e1',
        borderWidth: 1,
        textStyle: { color: '#0f172a', fontSize: 12 },
        formatter: (params: any) => {
          if (!params || params.length === 0) return ''
          const idx = params[0].dataIndex
          const item = hourly[idx]
          let html = `<div style="font-weight: 600; margin-bottom: 4px; border-bottom: 1px solid #e2e8f0; padding-bottom: 3px;">${item.t.replace('T', ' ')} IST</div>`
          html += `<div style="display: flex; justify-content: space-between; gap: 12px; color: #7e22ce;"><span>Boundary Layer Height (BLH):</span> <strong>${item.blh !== null ? item.blh.toFixed(1) + ' m' : 'N/A'}</strong></div>`
          html += `<div style="display: flex; justify-content: space-between; gap: 12px; color: #0284c7;"><span>10m Wind Speed:</span> <strong>${item.ws !== null ? item.ws.toFixed(2) + ' m/s' : 'N/A'}</strong></div>`
          html += `<div style="display: flex; justify-content: space-between; gap: 12px; color: #0d9488;"><span>Ventilation Coeff:</span> <strong>${item.vent !== null ? item.vent.toFixed(1) + ' m²/s' : 'N/A'}</strong></div>`
          if (item.temp !== null) {
            html += `<div style="display: flex; justify-content: space-between; gap: 12px; color: #64748b;"><span>Temp / RH:</span> <strong>${item.temp.toFixed(1)}°C / ${item.rh !== null ? item.rh + '%' : 'N/A'}</strong></div>`
          }
          return html
        },
      },
      legend: {
        data: ['Boundary Layer Height (m)', 'Ventilation Coeff (m²/s)', '10m Wind Speed (m/s)'],
        top: 8,
        right: 15,
        textStyle: { fontSize: 11, color: '#475569' },
      },
      grid: {
        top: 80,
        left: 55,
        right: 65,
        bottom: 50,
      },
      xAxis: {
        type: 'category' as const,
        data: timestamps,
        axisLine: { lineStyle: { color: '#cbd5e1' } },
        axisLabel: { color: '#64748b', fontSize: 10 },
      },
      yAxis: [
        {
          type: 'value' as const,
          name: 'Height / Vent (m, m²/s)',
          nameLocation: 'end',
          nameTextStyle: { color: '#64748b', fontSize: 10, align: 'left', padding: [0, 0, 4, 0] },
          splitLine: { lineStyle: { color: '#f1f5f9' } },
          axisLabel: { color: '#64748b', fontSize: 10 },
        },
        {
          type: 'value' as const,
          name: 'Wind (m/s)',
          nameLocation: 'end',
          nameTextStyle: { color: '#0284c7', fontSize: 10, align: 'right', padding: [0, 0, 4, 0] },
          splitLine: { show: false },
          axisLabel: { color: '#0284c7', fontSize: 10 },
        },
      ],
      series: [
        {
          name: 'Boundary Layer Height (m)',
          type: 'line',
          yAxisIndex: 0,
          data: blhData,
          showSymbol: false,
          lineStyle: { color: '#7e22ce', width: 2 },
          areaStyle: {
            color: 'rgba(126, 34, 206, 0.08)',
          },
        },
        {
          name: 'Ventilation Coeff (m²/s)',
          type: 'line',
          yAxisIndex: 0,
          data: ventData,
          showSymbol: false,
          lineStyle: { color: '#0d9488', width: 1.5, type: 'dashed' },
        },
        {
          name: '10m Wind Speed (m/s)',
          type: 'line',
          yAxisIndex: 1,
          data: wsData,
          showSymbol: false,
          lineStyle: { color: '#0284c7', width: 1.5 },
        },
      ],
    }
  }, [hourly])

  return (
    <div className="space-y-6">
      {/* Header & Mandatory Scientific Caveats */}
      <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs space-y-2">
        <div className="flex items-center gap-2 text-slate-900 font-semibold text-sm">
          <CloudSun className="w-4 h-4 text-purple-600" />
          <span>Area D — Regional Meteorological Dispersion Context (ECMWF ERA5)</span>
        </div>
        <p className="text-xs text-slate-600 leading-relaxed">
          Provides mesoscale atmospheric ventilation indicators (boundary layer height and 10m wind speed) to assess
          whether elevated concentrations occurred under regional stagnation or active dispersion.
        </p>

        {/* Spatial Footprint & Non-Causal Caveat Notice */}
        <div className="p-3 rounded-lg bg-purple-50/60 border border-purple-200/80 text-xs text-purple-950 space-y-1.5 mt-2">
          <div className="flex items-center gap-1.5 font-semibold text-purple-900 text-[11px]">
            <MapPin className="w-3.5 h-3.5 text-purple-700" />
            <span>Verified Spatial Scale & Grid Point Terminology:</span>
          </div>
          <p className="leading-relaxed text-[11px]">
            ERA5 native spatial resolution is approximately <strong>31 km</strong> (0.25° × 0.25° grid cell, ~28 km × 31 km at Mumbai latitude). All three CAAQMS stations in Mumbai reside within this single grid cell. Requested location (city center):{' '}
            <span className="font-mono font-semibold">19.0760° N, 72.8777° E</span>; API-resolved model grid point center:{' '}
            <span className="font-mono font-semibold">19.086115° N, 72.852910° E</span> (elevation: 6.0 m).
          </p>
          <p className="leading-relaxed text-[11px] font-medium text-purple-900 border-t border-purple-200/60 pt-1">
            <strong>Evidence Boundary:</strong> Reanalysis measures mesoscale atmospheric volume; it does not resolve
            street-canyon turbulence or local source plumes. Stagnation indicators correlate with atmospheric trapping
            potential, but do not prove a causal emission source or confirm thermal inversions ($dT/dz &gt; 0$).
          </p>
        </div>
      </div>

      {/* Episode Ledger State Alert (Available vs Unavailable) */}
      {isMetUnavailableInLedger ? (
        <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/60 space-y-2 text-xs">
          <div className="flex items-center gap-2 font-semibold text-amber-900">
            <AlertCircle className="w-4 h-4 text-amber-600" />
            <span>Regional Meteorological Summary Flag: Boundary Layer Height Unavailable Upstream (61 Episodes)</span>
          </div>
          <p className="text-amber-800 leading-relaxed">
            In the canonical Phase 3 analytical ledger, 61 candidate episodes have meteorological flags marked unavailable.
            A complete audit of the reanalysis dataset confirms the exact cause: upstream ECMWF ERA5 boundary layer height (BLH)
            was unrecorded/null in the Copernicus archive for 181 calendar dates (4,368 hours null across 2024–2025).
            All 61 unavailable episodes fall on dates matching this upstream BLH null pattern.
          </p>
          <p className="text-[11px] text-amber-700">
            <strong>Data Ledger State:</strong> Ground-station observations and reanalysis surface wind speed, temperature, and RH
            remain fully archived and are rendered below. However, because BLH was missing upstream, daily ventilation
            coefficients could not be calculated, preventing diagnostic stagnation screening.
          </p>
        </div>
      ) : (
        /* Summary Metric Cards with Verified Statistics & Explicit Threshold Checks */
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
          {/* Card 1: Boundary Layer Height */}
          <div className="p-3.5 rounded-xl border border-purple-200/80 bg-purple-50/30 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between text-purple-800 text-xs mb-1">
                <span className="font-semibold">Boundary Layer Height (BLH)</span>
                <Layers className="w-3.5 h-3.5 text-purple-600" />
              </div>
              <div className="text-2xl font-bold text-purple-950 font-mono">
                {era5?.avg_blh !== null && era5?.avg_blh !== undefined ? `${era5.avg_blh} m` : 'N/A'}
              </div>
              <p className="text-[11px] text-purple-700 mt-0.5">Episode Mean BLH</p>
            </div>

            <div className="mt-2.5 pt-2 border-t border-purple-200/60 text-[11px] space-y-0.5">
              <div className="flex justify-between text-purple-900">
                <span>Measured Min:</span>
                <span className="font-mono font-semibold">
                  {era5?.min_blh !== null && era5?.min_blh !== undefined ? `${era5.min_blh} m` : 'N/A'}
                </span>
              </div>
              <div className="flex justify-between text-[10px] text-purple-700">
                <span>Stagnation Screen:</span>
                <span className="font-mono">&lt; 400 m</span>
              </div>
              <div className="text-[10px] font-semibold pt-0.5">
                {era5?.min_blh !== null && era5?.min_blh !== undefined ? (
                  isStagnantBLH ? (
                    <span className="text-rose-700 font-medium">● Stagnant threshold reached (&lt;400m)</span>
                  ) : (
                    <span className="text-emerald-700 font-medium">○ Threshold not reached (≥400m active mixing)</span>
                  )
                ) : (
                  <span className="text-slate-400">Threshold not evaluated</span>
                )}
              </div>
            </div>
          </div>

          {/* Card 2: 10m Wind Speed */}
          <div className="p-3.5 rounded-xl border border-sky-200/80 bg-sky-50/30 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between text-sky-800 text-xs mb-1">
                <span className="font-semibold">10m Surface Wind Speed</span>
                <Wind className="w-3.5 h-3.5 text-sky-600" />
              </div>
              <div className="text-2xl font-bold text-sky-950 font-mono">
                {era5?.avg_ws !== null && era5?.avg_ws !== undefined ? `${era5.avg_ws} m/s` : 'N/A'}
              </div>
              <p className="text-[11px] text-sky-700 mt-0.5">Episode Mean Wind Speed</p>
            </div>

            <div className="mt-2.5 pt-2 border-t border-sky-200/60 text-[11px] space-y-0.5">
              <div className="flex justify-between text-sky-900">
                <span>Measured Min:</span>
                <span className="font-mono font-semibold">
                  {era5?.min_ws !== null && era5?.min_ws !== undefined ? `${era5.min_ws} m/s` : 'N/A'}
                </span>
              </div>
              <div className="flex justify-between text-[10px] text-sky-700">
                <span>Calm Air Screen:</span>
                <span className="font-mono">&lt; 2.2 m/s</span>
              </div>
              <div className="text-[10px] font-semibold pt-0.5">
                {era5?.min_ws !== null && era5?.min_ws !== undefined ? (
                  isCalmWind ? (
                    <span className="text-rose-700 font-medium">● Calm threshold reached (&lt;2.2m/s)</span>
                  ) : (
                    <span className="text-emerald-700 font-medium">○ Threshold not reached (≥2.2m/s ventilated)</span>
                  )
                ) : (
                  <span className="text-slate-400">Threshold not evaluated</span>
                )}
              </div>
            </div>
          </div>

          {/* Card 3: Ventilation Coefficient */}
          <div className="p-3.5 rounded-xl border border-teal-200/80 bg-teal-50/30 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between text-teal-800 text-xs mb-1">
                <span className="font-semibold">Ventilation Coefficient</span>
                <CloudSun className="w-3.5 h-3.5 text-teal-600" />
              </div>
              <div className="text-2xl font-bold text-teal-950 font-mono">
                {era5?.avg_vent !== null && era5?.avg_vent !== undefined ? `${era5.avg_vent} m²/s` : 'N/A'}
              </div>
              <p className="text-[11px] text-teal-700 mt-0.5">Episode Mean Ventilation</p>
            </div>

            <div className="mt-2.5 pt-2 border-t border-teal-200/60 text-[11px] space-y-0.5">
              <div className="flex justify-between text-teal-900">
                <span>Measured Min:</span>
                <span className="font-mono font-semibold">
                  {era5?.min_vent !== null && era5?.min_vent !== undefined ? `${era5.min_vent} m²/s` : 'N/A'}
                </span>
              </div>
              <p className="text-[10px] text-teal-800 leading-tight pt-0.5">
                <strong>Calculation:</strong> Mean of hourly (BLH × Wind Speed) products, not product of displayed averages.
              </p>
            </div>
          </div>

          {/* Card 4: Temperature & RH */}
          <div className="p-3.5 rounded-xl border border-slate-200 bg-white shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between text-slate-500 text-xs mb-1">
                <span className="font-semibold">Ambient Temp & RH</span>
                <Thermometer className="w-3.5 h-3.5 text-slate-600" />
              </div>
              <div className="text-2xl font-bold text-slate-900 font-mono">
                {era5?.avg_temp !== null && era5?.avg_temp !== undefined ? `${era5.avg_temp}°C` : 'N/A'}
              </div>
              <p className="text-[11px] text-slate-500 mt-0.5">Episode Mean Temperature</p>
            </div>

            <div className="mt-2.5 pt-2 border-t border-slate-100 text-[11px] space-y-0.5">
              <div className="flex justify-between text-slate-700">
                <span>Min Temp:</span>
                <span className="font-mono font-semibold">
                  {era5?.min_temp !== null && era5?.min_temp !== undefined ? `${era5.min_temp}°C` : 'N/A'}
                </span>
              </div>
              <div className="flex justify-between text-slate-700">
                <span>Mean RH:</span>
                <span className="font-mono font-semibold">
                  {era5?.avg_rh !== null && era5?.avg_rh !== undefined ? `${era5.avg_rh}%` : 'N/A'}
                </span>
              </div>
              <div className="flex justify-between text-[10px] text-slate-500">
                <span>Min RH:</span>
                <span className="font-mono">
                  {era5?.min_rh !== null && era5?.min_rh !== undefined ? `${era5.min_rh}%` : 'N/A'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Hourly ERA5 Series Chart */}
      {has_meteorology && hourly && hourly.length > 0 ? (
        <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs">
          <EChartsComponent option={chartOption} style={{ height: '380px', width: '100%' }} />
        </div>
      ) : (
        <div className="p-8 text-center text-slate-400 text-xs bg-slate-50 rounded-xl border border-dashed border-slate-200">
          <CloudSun className="w-8 h-8 text-slate-300 mx-auto mb-2" />
          <p className="font-semibold text-slate-700">No Hourly Reanalysis Series Available</p>
          <p className="text-[11px] text-slate-400 mt-0.5">
            Hourly ECMWF ERA5 records were not archived for this time window.
          </p>
        </div>
      )}
    </div>
  )
}
