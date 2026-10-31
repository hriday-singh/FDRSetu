import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  Clock,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  PlusCircle,
  ShieldCheck
} from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { api } from '@/api/client'
import type { Instrument, Alert } from '@/api/types'
import { StatusPill } from '@/components/ui/StatusPill'
import { TenureIndicator } from '@/components/ui/TenureIndicator'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { formatPaiseToRupees } from '@/lib/utils'

export const DashboardView: React.FC = () => {
  const { user } = useAuth()
  const [instruments, setInstruments] = useState<Instrument[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [counts, setCounts] = useState<Record<string, number>>({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setError(null)
        const [countsData, instData, alertsData] = await Promise.all([
          api.getDashboardCounts().catch(() => ({})),
          api.getInstruments({ limit: 10 }).catch(() => ({ items: [], total: 0, limit: 10, offset: 0 })),
          api.getAlerts({ limit: 10 }).catch(() => ({ items: [], total: 0, limit: 10, offset: 0 })),
        ])
        setCounts(countsData)
        setInstruments(instData.items || [])
        setAlerts(alertsData.items || [])
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to load dashboard data')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (!user) return null
  const isInstitution = user.role === 'institution'

  if (loading) {
    return (
      <div className="py-20 text-center text-xs text-muted">
        Loading statutory workspace from backend…
      </div>
    )
  }

  const totalPaise = instruments.reduce((sum, i) => sum + (i.principal || 0), 0)

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-rule">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">
            {isInstitution ? 'Institution Security Deposit Portal' : 'Statutory Scrutiny Workbench'}
          </h1>
          <p className="text-xs text-muted mt-0.5">
            {isInstitution
              ? `Institution #${user.institutionId || '-'} · Role: ${user.role}`
              : 'Regulatory surveillance, OCR discrepancy triage, and bank seal verification'}
          </p>
        </div>

        {isInstitution && (
          <div className="flex items-center gap-2">
            <Link
              to="/submit/online"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-accent-ink bg-accent hover:opacity-90 rounded-input shadow-key-accent transition-colors focus-visible:outline-2 focus-visible:outline-accent"
            >
              <PlusCircle className="w-3.5 h-3.5" aria-hidden="true" />
              Submit online deposit
            </Link>
            <Link
              to="/submit/legacy"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-ink bg-paper border border-rule hover:bg-paper-2 rounded-input transition-colors focus-visible:outline-2 focus-visible:outline-accent"
            >
              Submit legacy FDR
            </Link>
          </div>
        )}
      </div>

      {error && (
        <div className="p-3 bg-error-bg border border-error-border rounded-input text-xs text-error font-medium">
          {error}
        </div>
      )}

      {/* OFFICER WORKBENCH VIEW */}
      {!isInstitution && (
        <>
          {/* Key Metric Tiles */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
            <Link to="/queues/needs-correction" className="block focus-visible:outline-2 focus-visible:outline-accent rounded-card">
              <Card className="hover:border-accent hover:shadow-card transition-colors p-4 bg-paper">
                <div className="flex items-center justify-between text-muted mb-2">
                  <span className="text-xs font-medium text-ink-2">Pending Review</span>
                  <AlertTriangle className="w-4 h-4 text-warning" aria-hidden="true" />
                </div>
                <div className="text-2xl font-bold font-mono-numbers text-ink">
                  {counts.pending ?? 0}
                </div>
                <div className="mt-1 text-xs text-warning font-medium">
                  {counts.critical_alerts ? `${counts.critical_alerts} critical alerts` : 'Awaiting scrutiny'}
                </div>
              </Card>
            </Link>

            <Link to="/queues/needs-review" className="block focus-visible:outline-2 focus-visible:outline-accent rounded-card">
              <Card className="hover:border-accent hover:shadow-card transition-colors p-4 bg-paper">
                <div className="flex items-center justify-between text-muted mb-2">
                  <span className="text-xs font-medium text-ink-2">Active Instruments</span>
                  <ShieldCheck className="w-4 h-4 text-success" aria-hidden="true" />
                </div>
                <div className="text-2xl font-bold font-mono-numbers text-ink">
                  {counts.active ?? 0}
                </div>
                <div className="mt-1 text-xs text-muted font-medium">
                  Statutory custody active
                </div>
              </Card>
            </Link>

            <Link to="/queues/awaiting-bank" className="block focus-visible:outline-2 focus-visible:outline-accent rounded-card">
              <Card className="hover:border-accent hover:shadow-card transition-colors p-4 bg-paper">
                <div className="flex items-center justify-between text-muted mb-2">
                  <span className="text-xs font-medium text-ink-2">Expiring / Matured</span>
                  <Clock className="w-4 h-4 text-info" aria-hidden="true" />
                </div>
                <div className="text-2xl font-bold font-mono-numbers text-ink">
                  {(counts.expiring ?? 0) + (counts.matured ?? 0)}
                </div>
                <div className="mt-1 text-xs text-info font-medium">
                  {counts.expiring ?? 0} expiring, {counts.matured ?? 0} matured
                </div>
              </Card>
            </Link>

            <Link to="/queues/awaiting-clearance" className="block focus-visible:outline-2 focus-visible:outline-accent rounded-card">
              <Card className="hover:border-accent hover:shadow-card transition-colors p-4 bg-paper">
                <div className="flex items-center justify-between text-muted mb-2">
                  <span className="text-xs font-medium text-ink-2">Released / Renewed</span>
                  <CheckCircle2 className="w-4 h-4 text-success" aria-hidden="true" />
                </div>
                <div className="text-2xl font-bold font-mono-numbers text-ink">
                  {(counts.released ?? 0) + (counts.renewed ?? 0)}
                </div>
                <div className="mt-1 text-xs text-success font-medium">
                  {counts.released ?? 0} released, {counts.renewed ?? 0} renewed
                </div>
              </Card>
            </Link>
          </div>

          {/* Urgent Priority Cases Table */}
          <Card className="p-4 bg-paper">
            <CardHeader className="px-0 pt-0">
              <CardTitle>Recent Deposit Instruments</CardTitle>
              <Link
                to="/instruments"
                className="text-xs text-muted hover:text-ink font-medium flex items-center gap-1 focus-visible:outline-2 focus-visible:outline-accent rounded"
              >
                <span>View all</span> <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
              </Link>
            </CardHeader>

            {/* Desktop Table View */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-rule text-muted font-medium">
                    <th className="pb-2">ID</th>
                    <th className="pb-2">Instrument No.</th>
                    <th className="pb-2">Bank and Branch</th>
                    <th className="pb-2 text-right">Principal</th>
                    <th className="pb-2">Tenure Progress</th>
                    <th className="pb-2">Priority / Confirmation</th>
                    <th className="pb-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-rule">
                  {instruments.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-6 text-center text-muted">
                        No instruments registered yet.
                      </td>
                    </tr>
                  ) : (
                    instruments.map((inst) => (
                      <tr key={inst.id} className="hover:bg-paper-2 transition-colors">
                        <td className="py-2.5 font-mono-numbers text-muted">#{inst.id}</td>
                        <td className="py-2.5 font-mono-numbers font-medium text-ink">
                          <Link to={`/cases/${inst.id}`} className="hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded">
                            {inst.number}
                          </Link>
                        </td>
                        <td className="py-2.5 text-ink-2">
                          {inst.bank} {inst.branch ? `(${inst.branch})` : ''}
                        </td>
                        <td className="py-2.5 text-right font-mono-numbers font-semibold text-ink">
                          {formatPaiseToRupees(inst.principal)}
                        </td>
                        <td className="py-2.5">
                          {inst.issue_date && inst.maturity_date ? (
                            <TenureIndicator
                              issueDate={inst.issue_date}
                              maturityDate={inst.maturity_date}
                              isCompact={true}
                            />
                          ) : (
                            <span className="text-muted">-</span>
                          )}
                        </td>
                        <td className="py-2.5">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            {inst.review_priority && (
                              <StatusPill status={inst.review_priority} label={inst.review_priority} />
                            )}
                            <StatusPill status={inst.confirmation_status} />
                          </div>
                        </td>
                        <td className="py-2.5 text-right">
                          <Link
                            to={`/cases/${inst.id}`}
                            className="px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink focus-visible:outline-2 focus-visible:outline-accent"
                          >
                            Scrutinize
                          </Link>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Mobile Stacked Card View */}
            <div className="md:hidden divide-y divide-rule">
              {instruments.length === 0 ? (
                <div className="py-6 text-center text-muted text-xs">
                  No instruments registered yet.
                </div>
              ) : (
                instruments.map((inst) => (
                  <div key={inst.id} className="py-3 space-y-2">
                    <div className="flex items-center justify-between text-xs">
                      <Link to={`/cases/${inst.id}`} className="font-mono-numbers font-semibold text-ink hover:underline">
                        {inst.number}
                      </Link>
                      <span className="font-mono-numbers font-bold text-ink">
                        {formatPaiseToRupees(inst.principal)}
                      </span>
                    </div>
                    <div className="text-xs text-muted">
                      {inst.bank} {inst.branch ? `(${inst.branch})` : ''}
                    </div>
                    {inst.issue_date && inst.maturity_date && (
                      <TenureIndicator
                        issueDate={inst.issue_date}
                        maturityDate={inst.maturity_date}
                        isCompact={true}
                      />
                    )}
                    <div className="flex items-center justify-between pt-1">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        {inst.review_priority && (
                          <StatusPill status={inst.review_priority} label={inst.review_priority} />
                        )}
                        <StatusPill status={inst.confirmation_status} />
                      </div>
                      <Link
                        to={`/cases/${inst.id}`}
                        className="px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink"
                      >
                        Scrutinize
                      </Link>
                    </div>
                  </div>
                ))
              )}
            </div>
          </Card>

          {/* Active Alerts Stream */}
          <Card className="p-4 bg-paper">
            <CardHeader className="px-0 pt-0">
              <CardTitle>Active Lifecycle Alerts and Reminders</CardTitle>
              <Link to="/calendar" className="text-xs text-muted hover:text-ink font-medium focus-visible:outline-2 focus-visible:outline-accent rounded">
                Maturity calendar
              </Link>
            </CardHeader>
            <div className="space-y-2.5">
              {alerts.length === 0 ? (
                <p className="text-xs text-muted py-2">No active alerts pending acknowledgement.</p>
              ) : (
                alerts.map((al) => (
                  <div
                    key={al.id}
                    className="flex flex-col sm:flex-row sm:items-start justify-between text-xs border-b border-rule pb-2.5 last:border-0 gap-1 sm:gap-2"
                  >
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <StatusPill status={al.severity} label={`Level ${al.level}`} />
                        <span className="font-semibold text-ink">{al.kind}</span>
                        <span className="text-xs text-muted font-mono-numbers">Inst #{al.instrument_id}</span>
                      </div>
                      <p className="text-ink-2 text-xs mt-1">{al.message || 'Action required.'}</p>
                    </div>
                    <div className="text-xs text-muted sm:text-right font-mono-numbers shrink-0">
                      Due: {al.due_date}
                    </div>
                  </div>
                ))
              )}
            </div>
          </Card>
        </>
      )}

      {/* INSTITUTION PORTAL VIEW */}
      {isInstitution && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="p-4 bg-paper">
              <div className="text-xs text-muted mb-1">Total Guarantee Deposit Held</div>
              <div className="text-2xl font-bold font-mono-numbers text-ink">
                {formatPaiseToRupees(totalPaise)}
              </div>
              <p className="text-xs text-success mt-1 font-medium">
                Active statutory deposits
              </p>
            </Card>

            <Card className="p-4 bg-paper">
              <div className="text-xs text-muted mb-1">Active Statutory Instruments</div>
              <div className="text-2xl font-bold font-mono-numbers text-ink">
                {instruments.length} Instruments
              </div>
              <p className="text-xs text-muted mt-1 font-medium">
                {counts.active ?? 0} active, {counts.expiring ?? 0} expiring
              </p>
            </Card>

            <Card className="p-4 bg-paper">
              <div className="text-xs text-muted mb-1">Pending Releases</div>
              <div className="text-2xl font-bold font-mono-numbers text-ink">
                {counts.released ?? 0} Processed
              </div>
              <p className="text-xs text-accent mt-1 font-medium">
                <Link to="/release-desk" className="hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded">
                  View release status
                </Link>
              </p>
            </Card>
          </div>

          {/* Active Instruments Table */}
          <Card className="p-4 bg-paper">
            <CardHeader className="px-0 pt-0">
              <CardTitle>Registered Security Deposits</CardTitle>
            </CardHeader>
            {/* Desktop View */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-rule text-muted font-medium">
                    <th className="pb-2">Instrument No.</th>
                    <th className="pb-2">Bank and Branch</th>
                    <th className="pb-2 text-right">Principal</th>
                    <th className="pb-2">Tenure Progress</th>
                    <th className="pb-2">Status</th>
                    <th className="pb-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-rule">
                  {instruments.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="py-6 text-center text-muted">
                        No deposits on record. Submit your first FDR evidence above.
                      </td>
                    </tr>
                  ) : (
                    instruments.map((inst) => (
                      <tr key={inst.id} className="hover:bg-paper-2 transition-colors">
                        <td className="py-2.5 font-mono-numbers font-medium text-ink">
                          <Link to={`/cases/${inst.id}`} className="hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded">
                            {inst.number}
                          </Link>
                        </td>
                        <td className="py-2.5 text-ink-2">
                          {inst.bank} {inst.branch ? `(${inst.branch})` : ''}
                        </td>
                        <td className="py-2.5 text-right font-mono-numbers font-semibold text-ink">
                          {formatPaiseToRupees(inst.principal)}
                        </td>
                        <td className="py-2.5">
                          {inst.issue_date && inst.maturity_date ? (
                            <TenureIndicator
                              issueDate={inst.issue_date}
                              maturityDate={inst.maturity_date}
                              isCompact={true}
                            />
                          ) : (
                            <span className="text-muted">-</span>
                          )}
                        </td>
                        <td className="py-2.5">
                          <StatusPill status={inst.lifecycle_status || 'active'} />
                        </td>
                        <td className="py-2.5 text-right space-x-1.5">
                          <Link
                            to={`/submit/renewal/${inst.id}`}
                            className="px-2.5 py-1 text-xs rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink focus-visible:outline-2 focus-visible:outline-accent"
                          >
                            Renew
                          </Link>
                          <Link
                            to={`/cases/${inst.id}`}
                            className="px-2.5 py-1 text-xs rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink focus-visible:outline-2 focus-visible:outline-accent"
                          >
                            View
                          </Link>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Mobile Stacked Card View */}
            <div className="md:hidden divide-y divide-rule">
              {instruments.length === 0 ? (
                <div className="py-6 text-center text-muted text-xs">
                  No deposits on record. Submit your first FDR evidence above.
                </div>
              ) : (
                instruments.map((inst) => (
                  <div key={inst.id} className="py-3 space-y-2">
                    <div className="flex items-center justify-between text-xs">
                      <Link to={`/cases/${inst.id}`} className="font-mono-numbers font-semibold text-ink hover:underline">
                        {inst.number}
                      </Link>
                      <span className="font-mono-numbers font-bold text-ink">
                        {formatPaiseToRupees(inst.principal)}
                      </span>
                    </div>
                    <div className="text-xs text-muted">
                      {inst.bank} {inst.branch ? `(${inst.branch})` : ''}
                    </div>
                    {inst.issue_date && inst.maturity_date && (
                      <TenureIndicator
                        issueDate={inst.issue_date}
                        maturityDate={inst.maturity_date}
                        isCompact={true}
                      />
                    )}
                    <div className="flex items-center justify-between pt-1">
                      <StatusPill status={inst.lifecycle_status || 'active'} />
                      <div className="space-x-1.5">
                        <Link
                          to={`/submit/renewal/${inst.id}`}
                          className="px-2.5 py-1 text-xs rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink"
                        >
                          Renew
                        </Link>
                        <Link
                          to={`/cases/${inst.id}`}
                          className="px-2.5 py-1 text-xs rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink"
                        >
                          View
                        </Link>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </Card>
        </>
      )}
    </div>
  )
}
