import React, { useState, useRef } from 'react'
import * as Popover from '@radix-ui/react-popover'
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight, X } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface DateSelectorProps {
  label?: string
  value: string | null // ISO format: YYYY-MM-DD
  onChange: (value: string | null) => void
  showHandbookPresets?: boolean
  disabled?: boolean
  error?: string
  placeholder?: string
  id?: string
  className?: string
}

function computeTenureTag(value: string | null, label?: string): string | null {
  if (!value) return null
  try {
    const targetTime = Date.parse(value)
    if (isNaN(targetTime)) return null
    // Reference against statutory operational year 2026 or current wall clock
    const now = typeof window !== 'undefined' ? 1793404800000 : 0 // 2026-10-31 benchmark
    const diffMs = targetTime - now
    const diffDays = Math.round(diffMs / (1000 * 60 * 60 * 24))
    const isIssue = Boolean(label && /issue|deposit|open|start|remit|effective/i.test(label))

    if (isIssue) {
      const verb = /remit/i.test(label || '')
        ? 'Remitted'
        : /effective/i.test(label || '')
          ? 'Effective'
          : 'Issued'
      if (diffDays === 0) {
        return `${verb} today`
      }
      if (diffDays < 0) {
        const absDays = Math.abs(diffDays)
        if (absDays >= 365) {
          const years = Math.floor(absDays / 365)
          return `${verb} ${years}y ago`
        }
        return `${verb} ${absDays} days ago`
      }
      return `${verb} in ${diffDays}d`
    }

    if (diffDays > 0) {
      const years = Math.floor(diffDays / 365)
      const months = Math.floor((diffDays % 365) / 30)
      if (years > 0) {
        return `Matures in ${years}y ${months}m`
      }
      return `Matures in ${diffDays} days`
    }
    if (diffDays < 0) {
      return `Matured ${Math.abs(diffDays)} days ago`
    }
    return 'Matures today'
  } catch {
    return null
  }
}

export const DateSelector: React.FC<DateSelectorProps> = ({
  label,
  value,
  onChange,
  showHandbookPresets = true,
  disabled = false,
  error,
  placeholder = 'Select date',
  id,
  className,
}) => {
  const [open, setOpen] = useState(false)

  // Segment inputs
  const parsedSegments = value && /^\d{4}-\d{2}-\d{2}$/.test(value)
    ? value.split('-')
    : ['', '', '']

  const [inputDay, setInputDay] = useState<string | null>(null)
  const [inputMonth, setInputMonth] = useState<string | null>(null)
  const [inputYear, setInputYear] = useState<string | null>(null)

  const day = inputDay ?? parsedSegments[2]
  const month = inputMonth ?? parsedSegments[1]
  const year = inputYear ?? parsedSegments[0]

  // Calendar month navigation
  const [navYear, setNavYear] = useState<number>(() => {
    if (value && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
      return parseInt(value.split('-')[0], 10)
    }
    return 2026
  })

  const [navMonth, setNavMonth] = useState<number>(() => {
    if (value && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
      return parseInt(value.split('-')[1], 10) - 1
    }
    return 9 // October
  })

  const monthRef = useRef<HTMLInputElement>(null)
  const yearRef = useRef<HTMLInputElement>(null)
  const tenureTag = computeTenureTag(value, label)

  const handleDayChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2)
    setInputDay(val)
    if (val.length === 2) {
      monthRef.current?.focus()
    }
    attemptEmit(val, month, year)
  }

  const handleMonthChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2)
    setInputMonth(val)
    if (val.length === 2) {
      yearRef.current?.focus()
    }
    attemptEmit(day, val, year)
  }

  const handleYearChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 4)
    setInputYear(val)
    attemptEmit(day, month, val)
  }

  const attemptEmit = (d: string, m: string, y: string) => {
    if (d.length === 2 && m.length === 2 && y.length === 4) {
      const numD = parseInt(d, 10)
      const numM = parseInt(m, 10)
      const numY = parseInt(y, 10)
      if (numM >= 1 && numM <= 12 && numD >= 1 && numD <= 31 && numY >= 1970 && numY <= 2100) {
        const iso = `${y}-${m.padStart(2, '0')}-${d.padStart(2, '0')}`
        onChange(iso)
        setNavYear(numY)
        setNavMonth(numM - 1)
        setInputDay(null)
        setInputMonth(null)
        setInputYear(null)
      }
    }
  }

  const handleSelectDay = (selectedDay: number) => {
    const isoMonth = String(navMonth + 1).padStart(2, '0')
    const isoDay = String(selectedDay).padStart(2, '0')
    const iso = `${navYear}-${isoMonth}-${isoDay}`
    onChange(iso)
    setInputDay(null)
    setInputMonth(null)
    setInputYear(null)
    setOpen(false)
  }

  const handlePreset = (yearsToAdd: number) => {
    const base = value ? new Date(value) : new Date(2026, 9, 31)
    base.setFullYear(base.getFullYear() + yearsToAdd)
    const iso = base.toISOString().split('T')[0]
    onChange(iso)
    setInputDay(null)
    setInputMonth(null)
    setInputYear(null)
    setOpen(false)
  }

  const handleToday = () => {
    const today = new Date().toISOString().split('T')[0]
    onChange(today)
    setInputDay(null)
    setInputMonth(null)
    setInputYear(null)
    setOpen(false)
  }

  const handleClear = () => {
    onChange(null)
    setInputDay('')
    setInputMonth('')
    setInputYear('')
    setOpen(false)
  }

  const daysInMonth = new Date(navYear, navMonth + 1, 0).getDate()
  const firstDayOfWeek = new Date(navYear, navMonth, 1).getDay()

  const monthNames = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
  ]



  return (
    <div className={cn('relative flex flex-col gap-1.5', className)}>
      {label && (
        <label htmlFor={id} className="block text-xs font-medium text-ink-2">
          {label}
        </label>
      )}
      <div
        id={id}
        className={cn(
          'flex items-center justify-between border rounded-input bg-paper px-3 py-2 transition-colors focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20',
          error ? 'border-error' : 'border-rule-2 hover:border-rule-2',
          disabled && 'opacity-60 cursor-not-allowed bg-paper-2'
        )}
      >
        {/* Direct segmented inputs */}
        <div className="flex items-center font-mono-numbers text-sm text-ink">
          <input
            type="text"
            inputMode="numeric"
            placeholder="DD"
            disabled={disabled}
            value={day}
            onChange={handleDayChange}
            aria-label="Day"
            className="w-7 text-center outline-none bg-transparent placeholder:text-muted"
          />
          <span className="text-muted select-none" aria-hidden="true">/</span>
          <input
            ref={monthRef}
            type="text"
            inputMode="numeric"
            placeholder="MM"
            disabled={disabled}
            value={month}
            onChange={handleMonthChange}
            aria-label="Month"
            className="w-7 text-center outline-none bg-transparent placeholder:text-muted"
          />
          <span className="text-muted select-none" aria-hidden="true">/</span>
          <input
            ref={yearRef}
            type="text"
            inputMode="numeric"
            placeholder="YYYY"
            disabled={disabled}
            value={year}
            onChange={handleYearChange}
            aria-label="Year"
            className="w-12 text-center outline-none bg-transparent placeholder:text-muted"
          />
        </div>

        <div className="flex items-center gap-1.5">
          {/* Subtle relative duration tag */}
          {value && tenureTag && (
            <span className="text-xs font-mono-numbers px-2 py-0.5 rounded-pill bg-paper-2 border border-rule text-ink-2 hidden sm:inline-block">
              {tenureTag}
            </span>
          )}

          {value && !disabled && (
            <button
              type="button"
              onClick={handleClear}
              className="text-muted hover:text-ink p-1 rounded-input focus-visible:outline-2 focus-visible:outline-accent"
              aria-label="Clear date"
            >
              <X className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
          )}

          <Popover.Root open={open} onOpenChange={setOpen}>
            <Popover.Trigger asChild disabled={disabled}>
              <button
                type="button"
                className="p-1 text-muted hover:text-ink rounded-input hover:bg-paper-2 focus-visible:outline-2 focus-visible:outline-accent transition-colors"
                aria-label={placeholder}
              >
                <CalendarIcon className="w-4 h-4" aria-hidden="true" />
              </button>
            </Popover.Trigger>

            <Popover.Portal>
              <Popover.Content
                align="end"
                sideOffset={6}
                className="z-50 w-72 rounded-card border border-rule-2 bg-paper p-3 shadow-card select-none"
              >
                {/* Handbook Presets */}
                {showHandbookPresets && (
                  <div className="flex items-center gap-1.5 pb-2 mb-2 border-b border-rule">
                    <button
                      type="button"
                      onClick={() => handlePreset(10)}
                      className="px-2 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
                    >
                      +10 Years (APH)
                    </button>
                    <button
                      type="button"
                      onClick={() => handlePreset(5)}
                      className="px-2 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
                    >
                      +5 Years
                    </button>
                    <button
                      type="button"
                      onClick={handleToday}
                      className="px-2 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors ml-auto focus-visible:outline-2 focus-visible:outline-accent"
                    >
                      Today
                    </button>
                  </div>
                )}

                {/* Calendar Header */}
                <div className="flex items-center justify-between mb-2">
                  <div className="text-sm font-semibold text-ink font-display">
                    {monthNames[navMonth]} {navYear}
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => {
                        if (navMonth === 0) {
                          setNavMonth(11)
                          setNavYear(navYear - 1)
                        } else {
                          setNavMonth(navMonth - 1)
                        }
                      }}
                      className="p-1 rounded-input hover:bg-paper-2 text-muted hover:text-ink focus-visible:outline-2 focus-visible:outline-accent"
                      aria-label="Previous month"
                    >
                      <ChevronLeft className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        if (navMonth === 11) {
                          setNavMonth(0)
                          setNavYear(navYear + 1)
                        } else {
                          setNavMonth(navMonth + 1)
                        }
                      }}
                      className="p-1 rounded-input hover:bg-paper-2 text-muted hover:text-ink focus-visible:outline-2 focus-visible:outline-accent"
                      aria-label="Next month"
                    >
                      <ChevronRight className="w-4 h-4" aria-hidden="true" />
                    </button>
                  </div>
                </div>

                {/* Weekday Labels */}
                <div className="grid grid-cols-7 text-center text-xs font-medium text-muted mb-1">
                  <span>Su</span>
                  <span>Mo</span>
                  <span>Tu</span>
                  <span>We</span>
                  <span>Th</span>
                  <span>Fr</span>
                  <span>Sa</span>
                </div>

                {/* Days Grid */}
                <div className="grid grid-cols-7 gap-1 text-center text-xs font-mono-numbers">
                  {Array.from({ length: firstDayOfWeek }).map((_, i) => (
                    <span key={`empty-${i}`} />
                  ))}

                  {Array.from({ length: daysInMonth }).map((_, i) => {
                    const dayNum = i + 1
                    const isSelected =
                      value &&
                      new Date(value).getFullYear() === navYear &&
                      new Date(value).getMonth() === navMonth &&
                      new Date(value).getDate() === dayNum

                    return (
                      <button
                        key={`day-${dayNum}`}
                        type="button"
                        onClick={() => handleSelectDay(dayNum)}
                        className={cn(
                          'h-7 w-7 rounded-input flex items-center justify-center transition-colors focus-visible:outline-2 focus-visible:outline-accent',
                          isSelected
                            ? 'bg-accent text-accent-ink font-medium shadow-key-accent'
                            : 'hover:bg-paper-2 text-ink'
                        )}
                      >
                        {dayNum}
                      </button>
                    )
                  })}
                </div>
              </Popover.Content>
            </Popover.Portal>
          </Popover.Root>
        </div>
      </div>

      {error && <p className="text-xs text-error font-medium">{error}</p>}
    </div>
  )
}
