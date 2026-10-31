import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { api } from '@/api/client'
import type { Alert, Instrument } from '@/api/types'
import { Card } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { depositStatus, label } from '@/lib/labels'
import { formatDate, formatPaiseToRupees, relativeDays } from '@/lib/utils'

/** What an institution sees for one of its deposits. Read-only; staff use the case page. */
export const DepositView: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const [deposit, setDeposit] = useState<Instrument | null>(null)
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    const depositId = Number(id)
    Promise.all([api.getInstrument(depositId), api.getAlerts({ instrument_id: depositId, status: 'open' })])
      .then(([d, a]) => {
        if (ignore) return
        setDeposit(d)
        setAlerts(a.items)
      })
      .catch((err: unknown) => {
        if (!ignore) setError(err instanceof Error ? err.message : 'Could not load this deposit.')
      })
    return () => {
      ignore = true
    }
  }, [id])

  if (error) return <p className="text-sm text-error-fg">{error}</p>
  if (!deposit) return <p className="text-sm text-muted">Loading…</p>

  const status = depositStatus(deposit)
  const canAct = status === 'active' || status === 'expiring' || status === 'matured'

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <Link to="/" className="inline-flex items-center gap-1 text-xs text-muted hover:text-ink">
        <ArrowLeft className="w-3.5 h-3.5" aria-hidden="true" /> Back to my deposits
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">{deposit.number || 'Deposit'}</h1>
          <p className="text-sm text-muted mt-1">
            {deposit.bank}
            {deposit.branch ? `, ${deposit.branch}` : ''}
          </p>
        </div>
        <StatusPill status={status} className="text-sm px-3 py-1" />
      </div>

      <Card>
        <dl className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-4 text-sm">
          <Fact term="Amount" value={formatPaiseToRupees(deposit.principal)} />
          <Fact term="How it was made" value={label(deposit.route)} />
          <Fact term={deposit.route === 'online_payment' ? 'Date paid' : 'Issue date'} value={formatDate(deposit.issue_date)} />
          {deposit.maturity_date && (
            <Fact
              term="Maturity date"
              value={`${formatDate(deposit.maturity_date)} (${relativeDays(deposit.maturity_date)})`}
            />
          )}
          <Fact term="Bank confirmation" value={label(deposit.confirmation_status)} />
        </dl>
      </Card>

      {alerts.length > 0 && (
        <Card className="space-y-2">
          <h2 className="text-sm font-semibold text-ink">Needs your attention</h2>
          <ul className="space-y-2">
            {alerts.map((a) => (
              <li key={a.id} className="flex flex-wrap items-center gap-2 text-sm">
                <StatusPill status={a.kind} />
                <span className="text-ink-2">{a.message}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {canAct && (
        <div className="flex flex-wrap gap-3">
          <Link
            to={`/submit/renewal/${deposit.id}`}
            className="px-4 py-2 text-sm font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors"
          >
            Renew or replace
          </Link>
          <Link
            to={`/release/new?deposit=${deposit.id}`}
            className="px-4 py-2 text-sm font-medium rounded-input bg-accent text-accent-ink hover:opacity-90 transition-opacity"
          >
            Request release
          </Link>
        </div>
      )}
    </div>
  )
}

const Fact: React.FC<{ term: string; value: string }> = ({ term, value }) => (
  <div>
    <dt className="text-xs text-muted">{term}</dt>
    <dd className="font-medium text-ink mt-0.5">{value}</dd>
  </div>
)
