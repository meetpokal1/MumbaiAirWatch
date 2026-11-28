import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { CompletenessInspectorView } from '@/features/completeness/CompletenessInspectorView'
import type { DailyCompletenessDataset } from '@/types'

const mockDataset: DailyCompletenessDataset = {
  schema_version: '1.0.0',
  expected_slots_per_day: 96,
  slot_interval_minutes: 15,
  timezone: 'Asia/Kolkata (IST, UTC+05:30)',
  mask_encoding: '96-character binary string',
  stations: {
    site_5810: {
      pm25_ug_m3: {
        days: {
          '2024-01-01': {
            valid: 94,
            pct: 97.92,
            passes: true,
            mask: '1'.repeat(94) + '00',
          },
          '2024-01-02': {
            valid: 50,
            pct: 52.08,
            passes: false,
            mask: '1'.repeat(50) + '0'.repeat(46),
          },
        },
        total_days: 731,
        screen_passed_days: 620,
        quarantined_days: 111,
      },
      pm10_ug_m3: {
        days: {},
        total_days: 731,
        screen_passed_days: 600,
        quarantined_days: 131,
      },
    },
    site_5113: {
      pm25_ug_m3: { days: {}, total_days: 731, screen_passed_days: 550, quarantined_days: 181 },
      pm10_ug_m3: { days: {}, total_days: 731, screen_passed_days: 500, quarantined_days: 231 },
    },
    site_5413: {
      pm25_ug_m3: { days: {}, total_days: 731, screen_passed_days: 680, quarantined_days: 51 },
      pm10_ug_m3: { days: {}, total_days: 731, screen_passed_days: 650, quarantined_days: 81 },
    },
  },
}

vi.mock('@/lib/data/api', () => ({
  getDailyCompleteness: vi.fn().mockImplementation(() => Promise.resolve(mockDataset)),
}))

describe('Area F — Daily Completeness and Screening Inspector', () => {
  it('renders exact project-defined screening rule wording', async () => {
    render(<CompletenessInspectorView />)

    expect(
      await screen.findByText(
        /“Project-defined daily completeness screen: at least 72 of 96 expected 15-minute readings \(75%\).”/i
      )
    ).toBeInTheDocument()

    // Confirm it warns against misinterpreting as CPCB regulatory compliance
    expect(
      screen.getByText(/official CPCB regulatory compliance/i)
    ).toBeInTheDocument()
  })

  it('renders the 96-slot barcode and pass/quarantine status', async () => {
    render(<CompletenessInspectorView />)

    expect(await screen.findByText(/96-Slot Intraday Sampling Barcode/i)).toBeInTheDocument()
    expect(screen.getByText(/Passed Daily Screen \(≥75%\)/i)).toBeInTheDocument()
    expect(screen.getByText('94')).toBeInTheDocument() // valid readings
    expect(screen.getByText('97.9%')).toBeInTheDocument() // completeness %
  })

  it('renders quarantined station-day diagnostic policy when a day fails <72 slots', async () => {
    render(<CompletenessInspectorView />)

    await screen.findByText(/96-Slot Intraday Sampling Barcode/i)

    // Change date to 2024-01-02 (quarantined day with 50 slots)
    const dateInput = screen.getByDisplayValue('2024-01-01')
    fireEvent.change(dateInput, { target: { value: '2024-01-02' } })

    expect(screen.getByText(/Quarantined Station-Day \(<75%\)/i)).toBeInTheDocument()
    expect(screen.getByText(/Quarantined Station-Day Diagnostic Policy/i)).toBeInTheDocument()
    expect(screen.getByText('50')).toBeInTheDocument() // 50 valid
    expect(screen.getByText('46')).toBeInTheDocument() // 46 missing
  })
})
