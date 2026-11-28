import React from 'react'
import type { Manifest } from '@/types'
import { X, ShieldCheck, MapPin, Database, AlertCircle, ExternalLink } from 'lucide-react'

interface ProvenanceModalProps {
  manifest: Manifest | null
  isOpen: boolean
  onClose: () => void
}

export const ProvenanceModal: React.FC<ProvenanceModalProps> = ({ manifest, isOpen, onClose }) => {
  if (!isOpen || !manifest) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-fade-in">
      <div className="bg-white rounded-xl shadow-2xl border border-slate-200 max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between bg-slate-50">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="w-5 h-5 text-teal-600" />
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Data Provenance, Coordinates & Audit Contracts</h2>
              <p className="text-xs text-slate-500">Methodology: {manifest.methodology_version}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-200 transition-colors"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="p-6 overflow-y-auto space-y-6 text-sm text-slate-600">
          {/* Spatial Grid Resolution & Verified Coordinates */}
          <div className="p-4 rounded-lg bg-teal-50/60 border border-teal-200/80 space-y-2">
            <div className="flex items-center gap-2 text-teal-900 font-medium">
              <MapPin className="w-4 h-4 text-teal-700" />
              <span>ECMWF ERA5 Reanalysis Grid Coordinates</span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-teal-950 pt-1">
              <div>
                <p className="font-semibold text-teal-900">Requested Coordinates (City Center):</p>
                <p className="font-mono text-slate-700">
                  Lat {manifest.era5_reanalysis_metadata.request_coordinates.latitude.toFixed(6)}° N, Lon{' '}
                  {manifest.era5_reanalysis_metadata.request_coordinates.longitude.toFixed(6)}° E
                </p>
              </div>
              <div>
                <p className="font-semibold text-teal-900">Actual Resolved Grid Cell:</p>
                <p className="font-mono text-slate-700">
                  Lat {manifest.era5_reanalysis_metadata.resolved_grid_coordinates.latitude.toFixed(6)}° N, Lon{' '}
                  {manifest.era5_reanalysis_metadata.resolved_grid_coordinates.longitude.toFixed(6)}° E (Elev: {manifest.era5_reanalysis_metadata.elevation_m}m)
                </p>
              </div>
            </div>
            <p className="text-xs text-teal-900 leading-relaxed border-t border-teal-200/60 pt-2">
              <span className="font-semibold">Spatial Scale Note:</span> {manifest.era5_reanalysis_metadata.spatial_caveat}
            </p>
          </div>

          {/* CAAQMS Ground Stations */}
          <div className="space-y-2.5">
            <div className="flex items-center gap-2 text-slate-900 font-medium">
              <Database className="w-4 h-4 text-teal-600" />
              <span>Ground Monitoring Stations (MPCB / OpenCity Source)</span>
            </div>
            <div className="border border-slate-200 rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-100 text-slate-700 border-b border-slate-200">
                  <tr>
                    <th className="py-2 px-3">Station</th>
                    <th className="py-2 px-3">ID</th>
                    <th className="py-2 px-3">Coordinates</th>
                    <th className="py-2 px-3">Environment</th>
                    <th className="py-2 px-3">Source CSV</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                  {manifest.stations.map((st) => (
                    <tr key={st.station_id} className="hover:bg-slate-50">
                      <td className="py-2 px-3 font-sans font-medium text-slate-800">{st.station_name}</td>
                      <td className="py-2 px-3 text-teal-700">{st.station_id}</td>
                      <td className="py-2 px-3 text-slate-600">
                        {st.latitude.toFixed(4)}°N, {st.longitude.toFixed(4)}°E
                      </td>
                      <td className="py-2 px-3 font-sans text-slate-600">{st.environment_type}</td>
                      <td className="py-2 px-3 text-slate-500">
                        <a
                          href={st.raw_file_metadata.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-teal-600 hover:underline flex items-center gap-1 font-sans"
                        >
                          OpenCity <ExternalLink className="w-3 h-3" />
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Screening Rules & Thresholds */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-3.5 rounded-lg border border-slate-200 bg-slate-50">
              <p className="font-semibold text-slate-800 text-xs mb-1">Daily Completeness Screen (75%)</p>
              <p className="text-xs text-slate-600 leading-relaxed">
                Project-defined screening protocol: Station-days must possess at least 72 of 96 expected 15-minute
                intervals (75.0%). Days below this contract (442 station-days) were quarantined upstream to prevent
                sampling bias.
              </p>
            </div>
            <div className="p-3.5 rounded-lg border border-slate-200 bg-slate-50">
              <p className="font-semibold text-slate-800 text-xs mb-1">Screening Reference Standards</p>
              <p className="text-xs text-slate-600 leading-relaxed">
                PM2.5: 60.0 µg/m³ • PM10: 100.0 µg/m³ (CPCB 24-hr NAAQS reference screening level). Used for
                investigative triage; does not constitute a formal legal or regulatory adjudication.
              </p>
            </div>
          </div>

          {/* Scientific Caveats */}
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-slate-900 font-medium">
              <AlertCircle className="w-4 h-4 text-amber-600" />
              <span>Scientific Caveats & Evidence Boundaries</span>
            </div>
            <ul className="list-disc pl-5 space-y-1.5 text-xs text-slate-600">
              {manifest.scientific_caveats.map((cav, idx) => (
                <li key={idx} className="leading-relaxed">
                  {cav}
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-slate-200 bg-slate-50 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg text-xs font-medium text-slate-700 bg-white border border-slate-300 hover:bg-slate-100 transition-colors shadow-sm"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
