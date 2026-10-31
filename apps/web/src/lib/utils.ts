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

/** Date-only strings ("2026-10-30") are read as local dates so no timezone shifts the day. */
function parseDate(iso: string): Date {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso)
  return m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : new Date(iso)
}

/**
 * The one date format shown to people.
 * Example: "2026-10-30" -> "30 October 2026"
 */
export function formatDate(isoDate: string | null | undefined): string {
  if (!isoDate) return '-'
  const d = parseDate(isoDate)
  if (isNaN(d.getTime())) return isoDate
  return new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric' }).format(d)
}

// Fields the server stores in paise; every other field is shown as read.
const PAISE_FIELDS = new Set(['principal', 'lien_amount', 'maturity_value', 'amount_words', 'amount'])

/** A value the server understood from a document, written for people: dates and money formatted. */
export function formatFieldValue(field: string, value: string | null | undefined): string {
  if (!value) return '-'
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return formatDate(value)
  if (PAISE_FIELDS.has(field) && /^\d+$/.test(value)) return formatPaiseToRupees(Number(value))
  return value
}

/** Whole days from today until the date; negative when it has passed. */
export function daysUntil(isoDate: string, today: Date = new Date()): number {
  const d = parseDate(isoDate)
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  return Math.round((d.getTime() - start.getTime()) / 86_400_000)
}

function span(days: number): string {
  if (days >= 730) return `${Math.round(days / 365)} years`
  if (days >= 60) return `${Math.round(days / 30)} months`
  return `${days} days`
}

/** "today", "in 12 days", "in 4 months", "in 7 years", "3 days ago". */
export function relativeDays(isoDate: string | null | undefined, today: Date = new Date()): string {
  if (!isoDate) return ''
  const n = daysUntil(isoDate, today)
  if (isNaN(n)) return ''
  if (n === 0) return 'today'
  if (n === 1) return 'tomorrow'
  if (n === -1) return 'yesterday'
  return n > 0 ? `in ${span(n)}` : `${span(-n)} ago`
}
