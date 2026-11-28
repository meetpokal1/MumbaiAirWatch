import React, { useState } from 'react'
import { NavLink, Link } from 'react-router-dom'
import {
  Layers,
  Activity,
  Sliders,
  CloudSun,
  FileText,
  CalendarCheck2,
  Info,
  Menu,
  X,
} from 'lucide-react'
import { ProvenanceModal } from './ProvenanceModal'
import type { Manifest } from '@/types'

interface HeaderProps {
  manifest: Manifest | null
}

export const Header: React.FC<HeaderProps> = ({ manifest }) => {
  const [modalOpen, setModalOpen] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const navLinks = [
    { to: '/', label: 'Review Queue', icon: Layers, exact: true },
    { to: '/robustness', label: 'Robustness & Sensitivity', icon: Sliders },
    { to: '/meteorology', label: 'Regional Meteorology', icon: CloudSun },
    { to: '/evidence', label: 'Evidence Export', icon: FileText },
    { to: '/completeness', label: 'Completeness Inspector', icon: CalendarCheck2 },
  ]

  return (
    <>
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-md border-b border-slate-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16 gap-4">
            {/* Brand Logo & Title */}
            <div className="flex items-center gap-3">
              <Link to="/" className="flex items-center gap-2.5 group">
                <div className="w-9 h-9 rounded-lg bg-teal-700 flex items-center justify-center text-white shadow-sm ring-1 ring-teal-800/30 group-hover:bg-teal-800 transition-colors">
                  <Activity className="w-5 h-5 text-teal-100" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900 tracking-tight text-base sm:text-lg">Mumbai AirWatch</span>
                    <span className="hidden md:inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                      Historical Archive 2024–2025
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-500 hidden sm:block">
                    Pollution Episode Review & Evidence Intelligence
                  </p>
                </div>
              </Link>
            </div>

            {/* Desktop Navigation Links */}
            <nav className="hidden lg:flex items-center gap-1">
              {navLinks.map((link) => {
                const Icon = link.icon
                return (
                  <NavLink
                    key={link.to}
                    to={link.to}
                    end={link.exact}
                    className={({ isActive }) =>
                      `flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                        isActive
                          ? 'bg-teal-50 text-teal-800 border border-teal-200/80 shadow-xs'
                          : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                      }`
                    }
                  >
                    <Icon className="w-3.5 h-3.5" />
                    <span>{link.label}</span>
                  </NavLink>
                )
              })}
            </nav>

            {/* Right Action: Provenance & Audit Info + Mobile Toggle */}
            <div className="flex items-center gap-2">
              <button
                onClick={() => setModalOpen(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-200/80 transition-colors shadow-2xs"
                title="View Data Provenance, Station Coordinates & Methodology Caveats"
              >
                <Info className="w-3.5 h-3.5 text-teal-700" />
                <span className="hidden sm:inline">Data Provenance</span>
              </button>

              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="lg:hidden p-2 rounded-lg text-slate-500 hover:text-slate-800 hover:bg-slate-100"
                aria-label="Toggle navigation"
              >
                {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="lg:hidden border-t border-slate-200 bg-white px-4 pt-2 pb-4 space-y-1 shadow-lg animate-fade-in">
            <div className="py-2 px-3 mb-2 rounded bg-slate-50 border border-slate-200 text-xs text-slate-600 flex items-center justify-between">
              <span className="font-medium text-slate-700">Historical Scope</span>
              <span className="font-mono text-teal-800 text-[11px]">2024-01-01 to 2025-12-31</span>
            </div>
            {navLinks.map((link) => {
              const Icon = link.icon
              return (
                <NavLink
                  key={link.to}
                  to={link.to}
                  end={link.exact}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-teal-50 text-teal-800 font-semibold'
                        : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                    }`
                  }
                >
                  <Icon className="w-4 h-4 text-teal-600" />
                  <span>{link.label}</span>
                </NavLink>
              )
            })}
          </div>
        )}
      </header>

      {/* Provenance Modal */}
      <ProvenanceModal
        manifest={manifest}
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
      />
    </>
  )
}
