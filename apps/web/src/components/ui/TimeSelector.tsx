import React, { useRef } from 'react'
import { Clock } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface TimeSelectorProps {
  value: string // Format: "HH:mm" (24-hour)
  onChange: (value: string) => void
  disabled?: boolean
  className?: string
  id?: string
}

export const TimeSelector: React.FC<TimeSelectorProps> = ({
  value,
  onChange,
  disabled = false,
  className,
  id,
}) => {
  const minuteRef = useRef<HTMLInputElement>(null)

  // Parse 24h into 12h display
  let hours = '12'
  let minutes = '00'
  let isPm = false

  if (value && /^\d{2}:\d{2}$/.test(value)) {
    const [h, m] = value.split(':')
    const hNum = parseInt(h, 10)
    if (hNum >= 12) {
      isPm = true
      hours = String(hNum === 12 ? 12 : hNum - 12).padStart(2, '0')
    } else {
      isPm = false
      hours = String(hNum === 0 ? 12 : hNum).padStart(2, '0')
    }
    minutes = m
  }

  const updateTime = (newHours12: string, newMinutes: string, newIsPm: boolean) => {
    let h12 = parseInt(newHours12 || '12', 10)
    if (h12 < 1) h12 = 12
    if (h12 > 12) h12 = 12

    let h24 = h12
    if (newIsPm && h12 < 12) h24 = h12 + 12
    if (!newIsPm && h12 === 12) h24 = 0

    const formatted24 = `${String(h24).padStart(2, '0')}:${newMinutes.padStart(2, '0')}`
    onChange(formatted24)
  }

  const handleHoursChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2)
    if (val.length === 2) {
      minuteRef.current?.focus()
    }
    updateTime(val, minutes, isPm)
  }

  const handleMinutesChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2)
    updateTime(hours, val, isPm)
  }

  const toggleAmPm = () => {
    const nextPm = !isPm
    updateTime(hours, minutes, nextPm)
  }

  return (
    <div
      id={id}
      className={cn(
        'inline-flex items-center gap-1.5 border border-rule-2 rounded-input bg-paper px-3 py-2 text-sm text-ink transition-colors hover:border-rule-2 focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20',
        disabled && 'opacity-60 cursor-not-allowed bg-paper-2',
        className
      )}
    >
      <Clock className="w-4 h-4 text-muted mr-0.5 select-none" aria-hidden="true" />

      {/* Hours */}
      <input
        type="text"
        inputMode="numeric"
        disabled={disabled}
        placeholder="12"
        value={hours}
        onChange={handleHoursChange}
        aria-label="Hours"
        className="w-7 text-center font-mono-numbers outline-none bg-transparent placeholder:text-muted text-ink"
      />

      <span className="text-muted select-none" aria-hidden="true">:</span>

      {/* Minutes */}
      <input
        ref={minuteRef}
        type="text"
        inputMode="numeric"
        disabled={disabled}
        placeholder="00"
        value={minutes}
        onChange={handleMinutesChange}
        aria-label="Minutes"
        className="w-7 text-center font-mono-numbers outline-none bg-transparent placeholder:text-muted text-ink"
      />

      {/* AM/PM toggle */}
      <button
        type="button"
        disabled={disabled}
        onClick={toggleAmPm}
        className="ml-1 px-2 py-0.5 text-xs font-mono-numbers font-medium rounded-input bg-paper-2 hover:bg-paper-3 text-ink-2 hover:text-ink transition-colors select-none focus-visible:outline-2 focus-visible:outline-accent active:bg-paper-3"
      >
        {isPm ? 'PM' : 'AM'}
      </button>
    </div>
  )
}
