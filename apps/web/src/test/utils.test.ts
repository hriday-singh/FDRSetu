import { describe, it, expect } from 'vitest'
import { formatPaiseToRupees, formatRupees, formatDate, formatFieldValue, relativeDays } from '../lib/utils'

describe('Formatting Utilities', () => {
  it('formats integer paise into INR rupee strings correctly', () => {
    expect(formatPaiseToRupees(350000000)).toBe('₹ 35,00,000')
    expect(formatPaiseToRupees(0)).toBe('₹ 0')
    expect(formatPaiseToRupees(10050)).toBe('₹ 101')
  })

  it('formats whole rupee amounts with Indian grouping', () => {
    expect(formatRupees(3500000)).toBe('₹ 35,00,000')
    expect(formatRupees(0)).toBe('₹ 0')
  })

  it('formats dates consistently', () => {
    expect(formatDate('2026-10-31')).toBe('31 October 2026')
    expect(formatDate('2026-11-01')).toBe('1 November 2026')
    expect(formatDate(null)).toBe('-')
    expect(formatDate(undefined)).toBe('-')
  })

  it('formats values read from documents', () => {
    expect(formatFieldValue('maturity_date', '2034-04-15')).toBe('15 April 2034')
    expect(formatFieldValue('principal', '350000000')).toBe('₹ 35,00,000')
    expect(formatFieldValue('number', '2034')).toBe('2034')
    expect(formatFieldValue('bank', null)).toBe('-')
  })

  it('describes how far away a date is', () => {
    const today = new Date(2026, 9, 31)
    expect(relativeDays('2026-10-31', today)).toBe('today')
    expect(relativeDays('2026-11-01', today)).toBe('tomorrow')
    expect(relativeDays('2026-11-12', today)).toBe('in 12 days')
    expect(relativeDays('2026-10-28', today)).toBe('3 days ago')
    expect(relativeDays('2027-03-01', today)).toBe('in 4 months')
    expect(relativeDays('2034-04-14', today)).toBe('in 7 years')
  })
})
