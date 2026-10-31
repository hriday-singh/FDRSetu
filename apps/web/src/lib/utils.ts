import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

/**
 * Format currency amount into Indian Rupee format with ₹ symbol.
 * Example: 1500000 -> "₹ 15,00,000"
 */
export function formatRupees(amountInRupees: number | null | undefined): string {
  if (amountInRupees === null || amountInRupees === undefined || isNaN(amountInRupees)) {
    return '₹ 0'
  }
  const formatted = new Intl.NumberFormat('en-IN', {
    maximumFractionDigits: 0,
  }).format(amountInRupees)
  return `₹ ${formatted}`
}

/**
 * Format currency in Paise into Indian Rupee string.
 */
export function formatPaiseToRupees(paise: number | null | undefined): string {
  if (paise === null || paise === undefined || isNaN(paise)) {
    return '₹ 0'
  }
  return formatRupees(Math.round(paise / 100))
}

/**
 * Convert an amount in Rupees into verbal words (Indian numbering system).
 * Example: 1500000 -> "Rupees Fifteen Lakh Only"
 */
export function amountInWords(num: number | null | undefined): string {
  if (!num || num <= 0) return ''
  
  const a = [
    '', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine',
    'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
    'Seventeen', 'Eighteen', 'Nineteen'
  ]
  const b = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']

  function convertBelowThousand(n: number): string {
    if (n === 0) return ''
    if (n < 20) return a[n]
    const ten = Math.floor(n / 10)
    const unit = n % 10
    return `${b[ten]}${unit > 0 ? ' ' + a[unit] : ''}`
  }

  const crore = Math.floor(num / 10000000)
  num %= 10000000
  const lakh = Math.floor(num / 100000)
  num %= 100000
  const thousand = Math.floor(num / 1000)
  num %= 1000
  const hundred = Math.floor(num / 100)
  const rest = num % 100

  let str = ''
  if (crore > 0) str += `${convertBelowThousand(crore)} Crore `
  if (lakh > 0) str += `${convertBelowThousand(lakh)} Lakh `
  if (thousand > 0) str += `${convertBelowThousand(thousand)} Thousand `
  if (hundred > 0) str += `${convertBelowThousand(hundred)} Hundred `
  if (rest > 0) str += `${convertBelowThousand(rest)} `

  return `Rupees ${str.trim()} Only`
}

/**
 * Format ISO date string into Indian standard date string.
 * Example: "2026-10-31" -> "31 Oct 2026"
 */
export function formatDate(isoDate: string | null | undefined): string {
  if (!isoDate) return '-'
  try {
    const d = new Date(isoDate)
    if (isNaN(d.getTime())) return isoDate
    return new Intl.DateTimeFormat('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    }).format(d)
  } catch {
    return isoDate
  }
}
