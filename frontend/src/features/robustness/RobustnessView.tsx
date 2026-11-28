import React from 'react'
import type { EpisodeDetail } from '@/types'
import { formatConcentration } from '@/lib/utils'
import {
  CheckCircle2,
  AlertTriangle,
  Sliders,
  ShieldCheck,
  ShieldAlert,
} from 'lucide-react'

interface RobustnessViewProps {
  detail: EpisodeDetail
}

export const RobustnessView: React.FC<RobustnessViewProps> = ({ detail }) => {
  const { case_metadata: ep, robustness_metrics: rob, overlapping_events } = detail

  const isOutcomeChanged = ep.screening_outcome_changes_flag
  const hasQualityEvents = overlapping_events.length > 0

  return (
    <div className="space-y-6">
      {/* Header & Concept Explainer */}
      <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs space-y-2">
        <div className="flex items-center gap-2 text-slate-900 font-semibold text-sm">
          <Sliders className="w-4 h-4 text-teal-600" />
          <span>Area C — Quality Sensitivity & Scenario Robustness Matrix</span>
        </div>
        <p className="text-xs text-slate-600 leading-relaxed">
          Compares <strong className="text-slate-800">Scenario A (Raw Baseline)</strong> against{' '}
          <strong className="text-slate-800">Scenario B (Quality-Filtered)</strong> to determine whether documented
          sensor anomalies alter the findings or regulatory screening exceedance.
        </p>

        {/* Three Rigorous Distinctions Notice */}
        <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-600 space-y-1.5 mt-2">
          <p className="font-semibold text-slate-800 text-[11px] uppercase tracking-wider">
            Crucial Scientific Distinctions Maintained:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-[11px]">
            <div className="p-2 bg-white rounded border border-slate-200">
              <span className="font-semibold text-slate-800 block">1. Quality Event Overlap</span>
              <span>4 candidate episodes overlap hardware saturation, flatline, or optical drift events.</span>
            </div>
            <div className="p-2 bg-white rounded border border-slate-200">
              <span className="font-semibold text-slate-800 block">2. Numerical Delta</span>
              <span>
                Mean concentrations adjust when invalid readings are dropped ({rob.flagged_intervals_count} flagged
                intervals removed).
              </span>
            </div>
            <div className="p-2 bg-white rounded border border-slate-200">
              <span className="font-semibold text-rose-800 block">3. Screening Outcome Shift</span>
              <span>
                Only 1 episode (`EP-site_5413-pm10-20240603-095`) crosses below the 100 µg/m³ screening limit when
                filtered.
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Scenario A vs Scenario B Comparison Matrix */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Scenario A: Baseline */}
        <div className="p-5 rounded-xl border border-slate-200 bg-white shadow-xs space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Scenario A</span>
            <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-slate-100 text-slate-700">
              Raw Baseline Data
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-slate-50">
              <span className="text-slate-500">Valid 15-min Intervals:</span>
              <strong className="font-mono text-slate-800">{rob.valid_baseline_intervals} of {rob.total_intervals}</strong>
            </div>

            <div className="flex justify-between py-1 border-b border-slate-50">
              <span className="text-slate-500">Episode Mean Concentration:</span>
              <strong className="font-mono text-slate-900 text-sm">{formatConcentration(rob.baseline_mean)}</strong>
            </div>

            <div className="flex justify-between py-1 border-b border-slate-50">
              <span className="text-slate-500">Reference Limit (CPCB):</span>
              <span className="font-mono text-slate-600">{rob.baseline_mean !== null ? `${ep.reference_limit.toFixed(1)} µg/m³` : 'N/A'}</span>
            </div>

            <div className="flex justify-between py-1 items-center">
              <span className="text-slate-500">Screening Exceedance:</span>
              <span
                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                  rob.baseline_exceedance
                    ? 'bg-rose-50 text-rose-800 border border-rose-200'
                    : 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                }`}
              >
                {rob.baseline_exceedance ? 'Exceeds Reference' : 'Within Reference'}
              </span>
            </div>
          </div>
        </div>

        {/* Scenario B: Quality-Filtered */}
        <div className="p-5 rounded-xl border border-teal-200 bg-teal-50/20 shadow-xs space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-teal-100">
            <span className="text-xs font-bold text-teal-800 uppercase tracking-wider">Scenario B</span>
            <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-teal-100 text-teal-800">
              Quality-Filtered Data
            </span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex justify-between py-1 border-b border-teal-50">
              <span className="text-slate-500">Valid 15-min Intervals:</span>
              <strong className="font-mono text-teal-900">{rob.valid_filtered_intervals} of {rob.total_intervals}</strong>
            </div>

            <div className="flex justify-between py-1 border-b border-teal-50">
              <span className="text-slate-500">Episode Mean Concentration:</span>
              <strong className="font-mono text-teal-950 text-sm">{formatConcentration(rob.filtered_mean)}</strong>
            </div>

            <div className="flex justify-between py-1 border-b border-teal-50">
              <span className="text-slate-500">Concentration Delta (Scenario B – A):</span>
              <strong
                className={`font-mono text-sm ${
                  rob.delta_mean < 0
                    ? 'text-teal-700'
                    : rob.delta_mean > 0
                    ? 'text-amber-700'
                    : 'text-slate-600'
                }`}
              >
                {rob.delta_mean > 0 ? `+${rob.delta_mean.toFixed(2)}` : rob.delta_mean.toFixed(2)} µg/m³
              </strong>
            </div>

            <div className="flex justify-between py-1 items-center">
              <span className="text-slate-500">Screening Exceedance:</span>
              <span
                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                  rob.filtered_exceedance
                    ? 'bg-rose-50 text-rose-800 border border-rose-200'
                    : 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                }`}
              >
                {rob.filtered_exceedance ? 'Exceeds Reference' : 'Within Reference'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Robustness Assessment & Interpretation Shift */}
      <div
        className={`p-4 rounded-xl border ${
          isOutcomeChanged
            ? 'border-rose-300 bg-rose-50/50 text-rose-950'
            : hasQualityEvents
            ? 'border-amber-300 bg-amber-50/50 text-amber-950'
            : 'border-slate-200 bg-white text-slate-800'
        } shadow-xs space-y-2 text-xs`}
      >
        <div className="flex items-center gap-2 font-semibold">
          {isOutcomeChanged ? (
            <ShieldAlert className="w-4 h-4 text-rose-600" />
          ) : hasQualityEvents ? (
            <AlertTriangle className="w-4 h-4 text-amber-600" />
          ) : (
            <ShieldCheck className="w-4 h-4 text-teal-600" />
          )}
          <span>Interpretation & Sensitivity Callout</span>
        </div>
        <p className="leading-relaxed text-slate-700">{rob.interpretation_shift}</p>

        {isOutcomeChanged && (
          <div className="p-3 bg-white/80 rounded-lg border border-rose-200 text-rose-900 font-medium text-[11px]">
            <strong>Critical Finding:</strong> In this episode, baseline exceedance was artifactually caused by 8
            hardware saturation readings hitting 1000.0 µg/m³. Upon exclusion under Scenario B, the true mean drops
            below the 100.0 µg/m³ threshold, shifting the regulatory interpretation from an exceedance episode to a
            compliant period.
          </div>
        )}
      </div>

      {/* Overlapping Quality Events Detailed Audit */}
      <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-800 uppercase tracking-wider">
            Overlapping Sensor Reliability Events ({overlapping_events.length})
          </span>
          <span className="text-[11px] text-slate-400">
            Detected by automated sensor reliability audit module
          </span>
        </div>

        {overlapping_events.length === 0 ? (
          <div className="p-6 text-center text-slate-400 text-xs bg-slate-50/50 rounded-lg border border-dashed border-slate-200">
            <CheckCircle2 className="w-6 h-6 text-teal-600 mx-auto mb-1.5" />
            <p className="font-medium text-slate-700">No overlapping sensor reliability events flagged</p>
            <p className="text-[11px] text-slate-400">
              Sensor readings during this window showed continuous variance and within-range values without saturation or flatlining.
            </p>
          </div>
        ) : (
          <div className="border border-slate-200 rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100 text-slate-700 border-b border-slate-200">
                <tr>
                  <th className="py-2 px-3">Issue Type</th>
                  <th className="py-2 px-3">Severity</th>
                  <th className="py-2 px-3">Start (IST)</th>
                  <th className="py-2 px-3">End (IST)</th>
                  <th className="py-2 px-3 text-right">Duration</th>
                  <th className="py-2 px-3">Value</th>
                  <th className="py-2 px-3">Diagnostic Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                {overlapping_events.map((ev, idx) => (
                  <tr key={idx} className="hover:bg-slate-50">
                    <td className="py-2 px-3 font-semibold text-amber-900">{ev.issue_type}</td>
                    <td className="py-2 px-3">
                      <span className="px-1.5 py-0.5 rounded text-[10px] bg-amber-100 text-amber-800 font-sans font-medium">
                        {ev.severity}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-slate-600">
                      {ev.start_timestamp_local.slice(0, 16).replace('T', ' ')}
                    </td>
                    <td className="py-2 px-3 text-slate-600">
                      {ev.end_timestamp_local.slice(0, 16).replace('T', ' ')}
                    </td>
                    <td className="py-2 px-3 text-right font-sans text-slate-700 font-medium">
                      {ev.run_length_hours}h ({ev.run_length_intervals} ints)
                    </td>
                    <td className="py-2 px-3 font-bold text-rose-800">{ev.repeated_or_measured_value}</td>
                    <td className="py-2 px-3 font-sans text-slate-600 text-[11px]">{ev.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
