import React from 'react'
import { cn } from '@/lib/utils'

export type StatusVariant = 
  | 'active'
  | 'matured'
  | 'expiring'
  | 'renewed'
  | 'released'
  | 'closed'
  | 'unconfirmed'
  | 'confirmed_simbank'
  | 'confirmed_manual'
  | 'discrepancy'
  | 'pending_clearance'
  | 'low_confidence'
  | 'critical'
  | 'high'
  | 'medium'
  | 'low'

interface StatusPillProps {
  status: StatusVariant | string
  label?: string
  className?: string
}

const statusStyles: Record<string, { bgClass: string; fgClass: string; borderClass: string; defaultLabel: string }> = {
  active: {
    bgClass: 'bg-success-bg',
    fgClass: 'text-success-fg',
    borderClass: 'border-success-border',
    defaultLabel: 'Active',
  },
  matured: {
    bgClass: 'bg-warning-bg',
    fgClass: 'text-warning-fg',
    borderClass: 'border-warning-border',
    defaultLabel: 'Matured',
  },
  expiring: {
    bgClass: 'bg-error-bg',
    fgClass: 'text-error-fg',
    borderClass: 'border-error-border',
    defaultLabel: 'Expiring',
  },
  renewed: {
    bgClass: 'bg-info-bg',
    fgClass: 'text-info-fg',
    borderClass: 'border-info-border',
    defaultLabel: 'Renewed',
  },
  released: {
    bgClass: 'bg-paper-2',
    fgClass: 'text-ink-2',
    borderClass: 'border-rule',
    defaultLabel: 'Released',
  },
  closed: {
    bgClass: 'bg-paper-2',
    fgClass: 'text-muted',
    borderClass: 'border-rule',
    defaultLabel: 'Closed',
  },
  unconfirmed: {
    bgClass: 'bg-paper-3',
    fgClass: 'text-ink-2',
    borderClass: 'border-rule-2',
    defaultLabel: 'Unconfirmed',
  },
  confirmed_simbank: {
    bgClass: 'bg-simbank-bg',
    fgClass: 'text-simbank-fg',
    borderClass: 'border-simbank-border',
    defaultLabel: 'Confirmed (SimBank)',
  },
  confirmed_manual: {
    bgClass: 'bg-success-bg',
    fgClass: 'text-success-fg',
    borderClass: 'border-success-border',
    defaultLabel: 'Confirmed (Manual)',
  },
  discrepancy: {
    bgClass: 'bg-error-bg',
    fgClass: 'text-error-fg',
    borderClass: 'border-error-border',
    defaultLabel: 'Discrepancy',
  },
  pending_clearance: {
    bgClass: 'bg-warning-bg',
    fgClass: 'text-warning-fg',
    borderClass: 'border-warning-border',
    defaultLabel: 'Awaiting clearance',
  },
  low_confidence: {
    bgClass: 'bg-warning-bg',
    fgClass: 'text-warning-fg',
    borderClass: 'border-warning-border',
    defaultLabel: 'Low confidence',
  },
  critical: {
    bgClass: 'bg-error-bg',
    fgClass: 'text-error-fg',
    borderClass: 'border-error-border',
    defaultLabel: 'Critical',
  },
  high: {
    bgClass: 'bg-warning-bg',
    fgClass: 'text-warning-fg',
    borderClass: 'border-warning-border',
    defaultLabel: 'High',
  },
  medium: {
    bgClass: 'bg-info-bg',
    fgClass: 'text-info-fg',
    borderClass: 'border-info-border',
    defaultLabel: 'Medium',
  },
  low: {
    bgClass: 'bg-paper-2',
    fgClass: 'text-ink-2',
    borderClass: 'border-rule',
    defaultLabel: 'Low',
  },
}

export const StatusPill: React.FC<StatusPillProps> = ({ status, label, className }) => {
  const config = statusStyles[status] || {
    bgClass: 'bg-paper-2',
    fgClass: 'text-ink-2',
    borderClass: 'border-rule',
    defaultLabel: status,
  }

  return (
    <span
      className={cn(
        'inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-pill border select-none whitespace-nowrap',
        config.bgClass,
        config.fgClass,
        config.borderClass,
        className
      )}
    >
      {label || config.defaultLabel}
    </span>
  )
}
