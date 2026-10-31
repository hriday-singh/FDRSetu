import React, { useState, useEffect, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { Download } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument } from '@/api/types'
import { Card } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { depositStatus } from '@/lib/labels'
import { cn, daysUntil, formatDate, formatPaiseToRupees, relativeDays } from '@/lib/utils'

const HELD = new Set(['active', 'expiring', 'matured'])
const HORIZON_DAYS = 90

type Bucket = 'matured' | 'within30' | 'within60' | 'within90'

const BUCKETS: { key: Bucket; title: string; tone: string }[] = [
  { key: 'matured', title: 'Already matured', tone: 'text-error' },
  { key: 'within30', title: 'Within 30 days', tone: 'text-warning' },
  { key: 'within60', title: 'In 31 to 60 days', tone: 'text-ink' },
  { key: 'within90', title: 'In 61 to 90 days', tone: 'text-ink' },
]

function bucketFor(days: number): Bucket {
  if (days <= 0) return 'matured'
  if (days <= 30) return 'within30'
  if (days <= 60) return 'within60'
  return 'within90'
}

/** Deposits AICTE holds that mature in the next 90 days, or have matured and not been settled. */
export const CalendarView: React.FC = () => {
  const [deposits, setDeposits] = useState<Instrument[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    api
      .getInstruments({ limit: 100 })
      .then((res) => {
        if (!ignore) setDeposits(res.items)
      })
      .catch((err: unknown) => {
        if (!ignore) setError(err instanceof Error ? err.message : 'Could not load deposits.')
      })
      .finally(() => {
        if (!ignore) setLoading(false)
      })
    return () => {
      ignore = true
    }
  }, [])

  const upcoming = useMemo(
    () =>
      deposits
        .filter((d) => d.maturity_date && HELD.has(depositStatus(d)) && daysUntil(d.maturity_date) <= HORIZON_DAYS)
        .map((d) => ({ deposit: d, days: daysUntil(d.maturity_date as string) }))
        .sort((a, b) => a.days - b.days),
    [deposits]
  )

  const counts = useMemo(() => {
    const c: Record<Bucket, number> = { matured: 0, within30: 0, within60: 0, within90: 0 }
    for (const u of upcoming) c[bucketFor(u.days)] += 1
    return c
  }, [upcoming])

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">Maturing soon</h1>
          <p className="text-sm text-muted mt-1">Deposits that mature in the next {HORIZON_DAYS} days, soonest first.</p>
        </div>
        <button
          type="button"
          onClick={() => api.downloadReport('alerts', 'csv')}
          className="inline-flex items-center gap-1.5 self-start px-3 py-1.5 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
        >
          <Download className="w-3.5 h-3.5" aria-hidden="true" />
          Download list
        </button>
      </div>

      {error && (
        <div role="alert" className="p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {BUCKETS.map((b) => (
          <Card key={b.key} className="p-4">
            <div className="text-xs font-medium text-muted">{b.title}</div>
            <div className={cn('text-2xl font-bold font-mono-numbers mt-1', counts[b.key] > 0 ? b.tone : 'text-ink')}>
              {loading ? '…' : counts[b.key]}
            </div>
          </Card>
        ))}
      </div>

      <Card className="p-0 overflow-hidden">
        {loading ? (
          <p className="p-6 text-center text-sm text-muted">Loading…</p>
        ) : upcoming.length === 0 ? (
          <p className="p-6 text-center text-sm text-muted">Nothing matures in the next {HORIZON_DAYS} days.</p>
        ) : (
          <ul className="divide-y divide-rule">
            {upcoming.map(({ deposit: d, days }) => (
              <li key={d.id}>
                <Link
                  to={`/cases/${d.id}`}
                  className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 p-4 hover:bg-paper-2 transition-colors"
                >
                  <div className="sm:w-48 shrink-0">
                    <div className={cn('text-sm font-semibold', days <= 30 ? 'text-warning-fg' : 'text-ink', days <= 0 && 'text-error-fg')}>
                      {formatDate(d.maturity_date)}
                    </div>
                    <div className="text-xs text-muted">{relativeDays(d.maturity_date)}</div>
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium text-ink truncate">{d.number || `Deposit ${d.id}`}</div>
                    <div className="text-xs text-muted truncate">
                      {d.bank}
                      {d.branch ? `, ${d.branch}` : ''}
                    </div>
                  </div>
                  <div className="text-sm font-mono-numbers text-ink sm:text-right">{formatPaiseToRupees(d.principal)}</div>
                  <StatusPill status={depositStatus(d)} />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}
