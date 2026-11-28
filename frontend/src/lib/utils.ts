import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatConcentration(value: number | null | undefined, unit: string = 'µg/m³'): string {
  if (value === null || value === undefined || isNaN(value)) {
    return 'N/A'
  }
  return `${value.toFixed(1)} ${unit}`
}

export function formatPct(value: number | null | undefined): string {
  if (value === null || value === undefined || isNaN(value)) {
    return 'N/A'
  }
  return `${value.toFixed(1)}%`
}

export function formatDateRange(start: string, end: string): string {
  if (start === end) return start
  return `${start} – ${end}`
}

export function getDispositionBadgeClass(disposition: string): { bg: string; text: string; border: string } {
  if (disposition.includes('sensitive') || disposition.includes('Sensitive')) {
    return {
      bg: 'bg-amber-50',
      text: 'text-amber-800',
      border: 'border-amber-300',
    }
  }
  if (disposition.includes('stagnation screen not met') || disposition.includes('Further investigation')) {
    return {
      bg: 'bg-indigo-50',
      text: 'text-indigo-800',
      border: 'border-indigo-300',
    }
  }
  if (disposition.includes('Insufficient') || disposition.includes('insufficient')) {
    return {
      bg: 'bg-slate-50',
      text: 'text-slate-700',
      border: 'border-slate-300',
    }
  }
  // Default: Elevated under both scenarios
  return {
    bg: 'bg-rose-50',
    text: 'text-rose-800',
    border: 'border-rose-200',
  }
}

export function getDispersionBadgeClass(dispClass: string): { bg: string; text: string; border: string; label: string } {
  switch (dispClass) {
    case 'STAGNANT_ATMOSPHERE':
      return {
        bg: 'bg-purple-50',
        text: 'text-purple-800',
        border: 'border-purple-200',
        label: 'Stagnant (BLH <400m, WS <2.2m/s)',
      }
    case 'VENTILATED_ATMOSPHERE':
      return {
        bg: 'bg-emerald-50',
        text: 'text-emerald-800',
        border: 'border-emerald-200',
        label: 'Ventilated (BLH >600m, WS >3.5m/s)',
      }
    case 'MODERATE_DISPERSION':
      return {
        bg: 'bg-sky-50',
        text: 'text-sky-800',
        border: 'border-sky-200',
        label: 'Moderate Dispersion',
      }
    default:
      return {
        bg: 'bg-slate-50',
        text: 'text-slate-700',
        border: 'border-slate-200',
        label: 'Unknown / Quarantined Met',
      }
  }
}
