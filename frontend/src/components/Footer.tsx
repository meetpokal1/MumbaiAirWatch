import React from 'react'
import { Shield } from 'lucide-react'

export const Footer: React.FC = () => {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-white text-xs text-slate-500 py-6">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-slate-600">
          <Shield className="w-4 h-4 text-teal-600" />
          <span>
            <strong className="text-slate-800">Mumbai AirWatch</strong> — Evidence-Driven Decision Support System (Phase B2 Release)
          </span>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-slate-500 text-[11px]">
          <span>Single Source of Truth: Python/DuckDB Analytical Engine</span>
          <span>•</span>
          <span className="flex items-center gap-1">
            Ground Data: OpenCity India CAAQMS Archive
          </span>
          <span>•</span>
          <span className="flex items-center gap-1">
            Reanalysis: ECMWF ERA5 (Open-Meteo API)
          </span>
          <span>•</span>
          <span>Non-Realtime Historical Research (2024–2025)</span>
        </div>
      </div>
    </footer>
  )
}
