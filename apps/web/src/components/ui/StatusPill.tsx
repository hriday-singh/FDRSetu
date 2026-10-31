import React from 'react'
import { cn } from '@/lib/utils'
import { label as labelFor, tone as toneFor, type Tone } from '@/lib/labels'

interface StatusPillProps {
  /** Any status code from the API, e.g. "expiring" or "confirmed_simulator". */
  status: string | null | undefined
  /** Override the default wording. */
  label?: string
  className?: string
}

// One meaning per colour: green fine, amber needs attention, red problem, blue in progress.
const TONE_CLASSES: Record<Tone, string> = {
  good: 'bg-success-bg text-success-fg border-success-border',
  attention: 'bg-warning-bg text-warning-fg border-warning-border',
  problem: 'bg-error-bg text-error-fg border-error-border',
  progress: 'bg-info-bg text-info-fg border-info-border',
  neutral: 'bg-paper-2 text-ink-2 border-rule',
}

export const StatusPill: React.FC<StatusPillProps> = ({ status, label, className }) => (
  <span
    className={cn(
      'inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-pill border select-none whitespace-nowrap',
      TONE_CLASSES[toneFor(status)],
      className
    )}
  >
    {label || labelFor(status)}
  </span>
)
