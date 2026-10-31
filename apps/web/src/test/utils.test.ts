import { describe, it, expect } from 'vitest'
import { formatPaiseToRupees, formatRupees, formatDate } from '../lib/utils'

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
    const formatted = formatDate('2026-10-31')
    expect(formatted).toContain('2026')
    expect(formatDate(null)).toBe('-')
    expect(formatDate(undefined)).toBe('-')
  })
})
