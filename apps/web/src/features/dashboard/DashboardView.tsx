import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { api } from '@/api/client'
import type { Alert, Instrument } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { depositStatus } from '@/lib/labels'
import { DepositTable } from '@/features/deposits/DepositTable'
import { cn, formatDate, formatPaiseToRupees, relativeDays } from '@/lib/utils'

type Counts = Record<string, number>

const HELD = new Set(['active', 'expiring', 'matured'])

export const DashboardView: React.FC = () => {
  const { user } = useAuth()
  const isInstitution = user?.role === 'institution'
  const [counts, setCounts] = useState<Counts>({})
  const [deposits, setDeposits] = useState<Instrument[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    Promise.all([
      api.getDashboardCounts(),
      api.getInstruments({ limit: isInstitution ? 100 : 10 }),
      isInstitution ? Promise.resolve(null) : api.getAlerts({ status: 'open', limit: 10 }),
    ])
      .then(([c, d, a]) => {
        if (ignore) return
        setCounts(c)
        setDeposits(d.items)
        setAlerts(a?.items ?? [])
      })
      .catch((err: unknown) => {
        if (!ignore) setError(err instanceof Error ? err.message : 'Could not load your dashboard.')
      })
      .finally(() => {
        if (!ignore) setLoading(false)
      })
    return () => {
      ignore = true
    }
  }, [isInstitution])

  if (!user) return null
  if (loading) return <p className="py-20 text-center text-sm text-muted">Loading…</p>

  const n = (key: string) => counts[key] ?? 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">
            {isInstitution ? 'My deposits' : 'Home'}
          </h1>
          <p className="text-sm text-muted mt-1">
            {isInstitution ? user.institutionName ?? 'Your security deposits with AICTE' : `Welcome back, ${user.name}`}
          </p>
        </div>
        {isInstitution && (
          <Link
            to="/submit"
            className="inline-flex items-center gap-1.5 self-start px-4 py-2 text-sm font-medium text-accent-ink bg-accent rounded-input shadow-key-accent hover:opacity-90 transition-opacity focus-visible:outline-2 focus-visible:outline-accent"
          >
            <Plus className="w-4 h-4" aria-hidden="true" /> Add a deposit
          </Link>
        )}
      </div>

      {error && (
        <div role="alert" className="p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
          {error}
        </div>
      )}

      {isInstitution ? (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <StatCard
            title="Total held by AICTE"
            value={formatPaiseToRupees(
              deposits.filter((d) => HELD.has(depositStatus(d))).reduce((sum, d) => sum + d.principal, 0)
            )}
          />
          <StatCard title="Active" value={n('active')} tone={n('active') > 0 ? 'good' : undefined} />
          <StatCard
            title="Being checked"
            value={n('in_review')}
            hint="AICTE is reviewing these"
            tone={n('in_review') > 0 ? 'progress' : undefined}
          />
          <StatCard
            title="Needs your action"
            value={n('expiring') + n('matured') + n('returned')}
            hint="Maturing soon, matured or sent back"
            tone={n('expiring') + n('matured') + n('returned') > 0 ? 'attention' : undefined}
          />
        </div>
      ) : (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <StatCard
            title="Waiting for review"
            value={n('pending')}
            to="/queues/needs-review"
            tone={n('pending') > 0 ? 'progress' : undefined}
          />
          <StatCard
            title="Maturing soon"
            value={n('expiring')}
            to="/calendar"
            tone={n('expiring') > 0 ? 'attention' : undefined}
          />
          <StatCard
            title="Bank mismatches"
            value={n('discrepancy')}
            to="/instruments?status=mismatch"
            tone={n('discrepancy') > 0 ? 'problem' : undefined}
          />
          <StatCard
            title="Releases in progress"
            value={n('release_requested') + n('cleared')}
            to="/release-desk"
          />
        </div>
      )}

      {!isInstitution && (
        <Card>
          <CardHeader>
            <CardTitle>Needs attention</CardTitle>
            <Link to="/calendar" className="text-xs text-muted hover:text-ink">
              See all maturing deposits
            </Link>
          </CardHeader>
          {alerts.length === 0 ? (
            <p className="text-sm text-muted">Nothing needs attention right now.</p>
          ) : (
            <ul className="divide-y divide-rule">
              {alerts.map((a) => (
                <li key={a.id} className="py-2.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1.5">
                  <div className="flex flex-wrap items-center gap-2 text-sm">
                    <StatusPill status={a.kind} />
                    <Link to={`/cases/${a.instrument_id}`} className="text-ink-2 hover:text-ink hover:underline">
                      {a.message}
                    </Link>
                  </div>
                  <span className="text-xs text-muted shrink-0">
                    Due {formatDate(a.due_date)} ({relativeDays(a.due_date)})
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>{isInstitution ? 'Your deposits' : 'Latest deposits'}</CardTitle>
          {!isInstitution && (
            <Link to="/instruments" className="text-xs text-muted hover:text-ink">
              See all deposits
            </Link>
          )}
        </CardHeader>
        <DepositTable deposits={deposits} linkTo={(id) => (isInstitution ? `/deposits/${id}` : `/cases/${id}`)} />
      </Card>
    </div>
  )
}

type CardTone = 'good' | 'attention' | 'problem' | 'progress'

const TONE_TEXT: Record<CardTone, string> = {
  good: 'text-success',
  attention: 'text-warning',
  problem: 'text-error',
  progress: 'text-info',
}

const StatCard: React.FC<{ title: string; value: React.ReactNode; hint?: string; to?: string; tone?: CardTone }> = ({
  title,
  value,
  hint,
  to,
  tone,
}) => {
  const body = (
    <>
      <div className="text-xs font-medium text-muted">{title}</div>
      <div className={cn('text-2xl font-bold font-mono-numbers mt-1', tone ? TONE_TEXT[tone] : 'text-ink')}>{value}</div>
      {hint && <div className="text-xs text-muted mt-1">{hint}</div>}
    </>
  )
  const base = 'block rounded-card border border-rule bg-paper p-4 shadow-card'
  return to ? (
    <Link to={to} className={cn(base, 'transition-colors hover:bg-paper-2 focus-visible:outline-2 focus-visible:outline-accent')}>
      {body}
    </Link>
  ) : (
    <div className={base}>{body}</div>
  )
}
