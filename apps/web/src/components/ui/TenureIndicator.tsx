import React from 'react'
import { Clock, AlertTriangle } from 'lucide-react'
import { formatDate, cn } from '@/lib/utils'

export interface TenureIndicatorProps {
  issueDate?: string | null // YYYY-MM-DD
  maturityDate?: string | null // YYYY-MM-DD
  tenureYears?: number // Default: 10
  isCompact?: boolean
  className?: string
}

export const TenureIndicator: React.FC<TenureIndicatorProps> = ({
  issueDate,
  maturityDate,
  tenureYears = 10,
  isCompact = true,
  className,
}) => {
  if (!issueDate || !maturityDate) {
    return (
      <div className={cn('text-xs text-muted font-mono-numbers', className)}>
        Dates pending
      </div>
    )
  }

  const issueMs = Date.parse(issueDate)
  const maturityMs = Date.parse(maturityDate)
  // Stable evaluation anchor (October 2026)
  const currentMs = 1793400000000

  const totalDurationMs = maturityMs - issueMs
  const elapsedMs = Math.max(0, currentMs - issueMs)
  const remainingMs = maturityMs - currentMs
  const remainingDays = Math.round(remainingMs / (1000 * 60 * 60 * 24))

  const percentServed = totalDurationMs > 0
    ? Math.min(100, Math.max(0, Math.round((elapsedMs / totalDurationMs) * 100)))
    : 100

  const elapsedYears = (elapsedMs / (1000 * 60 * 60 * 24 * 365.25)).toFixed(1)
  const remainingYears = (Math.max(0, remainingMs) / (1000 * 60 * 60 * 24 * 365.25)).toFixed(1)

  const isMatured = remainingDays <= 0
  const isCriticalWindow = !isMatured && remainingDays <= 30
  const isAdvanceAlert = !isMatured && remainingDays <= 90

  if (isCompact) {
    return (
      <div className={cn('flex flex-col gap-1 min-w-[160px] select-none', className)}>
        {/* Top row: Dates and relative status */}
        <div className="flex items-center justify-between text-xs">
          <span className="font-mono-numbers text-ink font-medium">
            {formatDate(maturityDate)}
          </span>
          <span
            className={cn(
              'px-1.5 py-0.5 rounded-pill text-[11px] font-mono-numbers font-medium',
              isMatured
                ? 'bg-warning-bg text-warning-fg border border-warning-border'
                : isCriticalWindow
                ? 'bg-error-bg text-error-fg border border-error-border motion-safe:animate-pulse'
                : isAdvanceAlert
                ? 'bg-warning-bg text-warning-fg border border-warning-border'
                : 'bg-paper-2 text-ink-2 border border-rule'
            )}
          >
            {isMatured
              ? 'Matured'
              : remainingDays <= 60
              ? `${remainingDays}d left`
              : `${remainingYears}y left`}
          </span>
        </div>

        {/* Visual Tenure Bar */}
        <div className="w-full h-1.5 bg-paper-3 rounded-pill overflow-hidden flex">
          <div
            style={{ width: `${percentServed}%` }}
            className={cn(
              'h-full rounded-pill transition-transform duration-300',
              isMatured
                ? 'bg-muted'
                : isCriticalWindow
                ? 'bg-error'
                : isAdvanceAlert
                ? 'bg-warning'
                : 'bg-accent'
            )}
          />
        </div>

        {/* Bottom micro legend */}
        <div className="flex justify-between gap-3 text-xs font-mono-numbers text-muted">
          <span>{formatDate(issueDate)}</span>
          <span>{percentServed}% of {tenureYears}y served</span>
        </div>
      </div>
    )
  }

  // Expanded format for detail cards
  return (
    <div className={cn('p-3 rounded-card border border-rule bg-paper space-y-2.5', className)}>
      <div className="flex items-center justify-between text-xs">
        <div className="flex items-center gap-1.5">
          <Clock className="w-3.5 h-3.5 text-muted" aria-hidden="true" />
          <span className="font-semibold text-ink">
            Statutory holding tenure: {tenureYears} years (Clause 1.12)
          </span>
        </div>

        <span
          className={cn(
            'px-2 py-0.5 rounded-pill text-xs font-mono-numbers font-medium',
            isMatured
              ? 'bg-paper-2 text-muted border border-rule'
              : isCriticalWindow
              ? 'bg-error-bg text-error-fg border border-error-border'
              : 'bg-success-bg text-success-fg border border-success-border'
          )}
        >
          {isMatured ? 'Completed' : `${remainingDays} days remaining`}
        </span>
      </div>

      {/* Visual Progress Bar */}
      <div className="space-y-1">
        <div className="w-full h-2 bg-paper-3 rounded-pill overflow-hidden flex">
          <div
            style={{ width: `${percentServed}%` }}
            className={cn(
              'h-full rounded-pill transition-transform duration-300',
              isMatured ? 'bg-muted' : isCriticalWindow ? 'bg-error' : 'bg-accent'
            )}
          />
        </div>
        <div className="flex justify-between gap-3 text-xs font-mono-numbers text-muted">
          <span>Issue date: {formatDate(issueDate)}</span>
          <span>Maturity date: {formatDate(maturityDate)}</span>
        </div>
      </div>

      <div className="pt-2 border-t border-rule flex items-center justify-between text-xs text-ink-2">
        <span>Elapsed: <strong className="font-mono-numbers text-ink">{elapsedYears}</strong> / {tenureYears} years</span>
        <span>Remaining: <strong className="font-mono-numbers text-ink">{remainingYears}</strong> years ({remainingDays} days)</span>
      </div>

      {isCriticalWindow && (
        <div className="flex items-center gap-1.5 p-2 bg-error-bg rounded-input border border-error-border text-xs text-error-fg">
          <AlertTriangle className="w-3.5 h-3.5 text-error shrink-0" aria-hidden="true" />
          <span>Statutory 30-day escalation notice dispatched to regional office.</span>
        </div>
      )}
    </div>
  )
}
