import React from 'react'
import { amountInWords, cn } from '@/lib/utils'

export interface RupeeInputProps {
  value: number | null // Amount in Rupees
  onChange: (value: number | null) => void
  presets?: number[] // Quick amount presets in Rupees
  disabled?: boolean
  placeholder?: string
  error?: string
  id?: string
  className?: string
}

export const RupeeInput: React.FC<RupeeInputProps> = ({
  value,
  onChange,
  presets = [500000, 1500000, 3500000, 7000000],
  disabled = false,
  placeholder = '0',
  error,
  id,
  className,
}) => {
  // Format the numeric value with Indian thousands separators
  const displayValue = value !== null && value !== undefined && !isNaN(value)
    ? new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(value)
    : ''

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const rawDigits = e.target.value.replace(/\D/g, '')
    if (!rawDigits) {
      onChange(null)
      return
    }
    const num = parseInt(rawDigits, 10)
    onChange(num)
  }

  const words = amountInWords(value)

  return (
    <div className={cn('flex flex-col gap-1.5', className)}>
      <div
        id={id}
        className={cn(
          'flex items-center border rounded-input bg-paper px-3 py-2 transition-colors focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20',
          error ? 'border-error' : 'border-rule-2 hover:border-rule-2',
          disabled && 'opacity-60 cursor-not-allowed bg-paper-2'
        )}
      >
        <span className="text-muted font-mono-numbers text-sm mr-2 select-none" aria-hidden="true">₹</span>
        <input
          type="text"
          inputMode="numeric"
          disabled={disabled}
          placeholder={placeholder}
          value={displayValue}
          onChange={handleChange}
          aria-label="Amount in rupees"
          className="w-full text-sm font-mono-numbers text-ink outline-none bg-transparent placeholder:text-muted"
        />
      </div>

      {/* Verbal Words Subtitle */}
      {words && (
        <p className="text-xs text-muted px-1 select-none">
          {words}
        </p>
      )}

      {/* Quick Amount Chips */}
      {presets && presets.length > 0 && !disabled && (
        <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
          {Array.from(new Set(presets)).map((preset, idx) => {
            const isSelected = value === preset
            const label = preset >= 10000000
              ? `₹ ${preset / 10000000} Cr`
              : `₹ ${preset / 100000} Lakh`

            return (
              <button
                key={`${preset}-${idx}`}
                type="button"
                onClick={() => onChange(preset)}
                className={cn(
                  'px-2.5 py-1 text-xs font-mono-numbers rounded-input border transition-colors focus-visible:outline-2 focus-visible:outline-accent active:bg-paper-3',
                  isSelected
                    ? 'border-accent bg-accent text-accent-ink font-medium shadow-key-accent'
                    : 'border-rule-2 bg-paper-2 hover:bg-paper-3 text-ink-2'
                )}
              >
                {label}
              </button>
            )
          })}
        </div>
      )}

      {error && <p className="text-xs text-error font-medium">{error}</p>}
    </div>
  )
}
