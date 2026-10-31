import React, { useState, useEffect, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { Calendar as CalendarIcon, Clock, Download } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument, Alert } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { formatPaiseToRupees, formatDate } from '@/lib/utils'

export const CalendarView: React.FC = () => {
  const currentMonth = 'October 2026'
  const [instruments, setInstruments] = useState<Instrument[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let ignore = false
    async function load() {
      try {
        const [instRes, alertRes] = await Promise.all([
          api.getInstruments({ limit: 100 }).catch(() => ({ items: [], total: 0, limit: 100, offset: 0 })),
          api.getAlerts({ limit: 50 }).catch(() => ({ items: [], total: 0, limit: 50, offset: 0 })),
        ])
        if (!ignore) {
          setInstruments(instRes.items || [])
          setAlerts(alertRes.items || [])
        }
      } finally {
        if (!ignore) setLoading(false)
      }
    }
    load()
    return () => {
      ignore = true
    }
  }, [])

  // Dynamic window calculations based on anchor date: October 31, 2026
  const windowCounts = useMemo(() => {
    const anchorMs = Date.parse('2026-10-31')
    let window90 = 0
    let window60 = 0
    let window30 = 0
    let matured = 0

    instruments.forEach((inst) => {
      if (!inst.maturity_date) return
      const matMs = Date.parse(inst.maturity_date)
      const diffDays = Math.round((matMs - anchorMs) / (1000 * 60 * 60 * 24))

      if (diffDays <= 0) {
        matured += 1
      } else if (diffDays <= 30) {
        window30 += 1
      } else if (diffDays <= 60) {
        window60 += 1
      } else if (diffDays <= 90) {
        window90 += 1
      }
    })

    return { window90, window60, window30, matured }
  }, [instruments])

  const maturingItems = useMemo(() => {
    return [...instruments]
      .filter((i) => i.maturity_date)
      .sort((a, b) => (a.maturity_date || '').localeCompare(b.maturity_date || ''))
      .slice(0, 10)
  }, [instruments])

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-3 border-b border-rule gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">
            Maturity Surveillance and Alert Centre
          </h1>
          <p className="text-xs text-muted mt-0.5">
            Automated surveillance of statutory deposit expiries across statutory notification windows (Clause 1.4)
          </p>
        </div>
        <button
          type="button"
          onClick={() => api.downloadReport('alerts', 'csv')}
          className="text-xs px-3 py-1.5 rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink flex items-center gap-1.5 transition-colors self-start sm:self-auto focus-visible:outline-2 focus-visible:outline-accent"
          title="Download statutory alert register CSV"
        >
          <Download className="w-3.5 h-3.5" aria-hidden="true" />
          <span>Export Alert Register (CSV)</span>
        </button>
      </div>

      {/* Alert Window Tiles */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="bg-paper p-4">
          <div className="text-xs text-muted font-medium">90-Day Advance Window</div>
          <div className="text-2xl font-bold font-mono-numbers text-ink mt-1">
            {loading ? '…' : windowCounts.window90}
          </div>
          <div className="text-xs text-muted mt-1">Early notification queue</div>
        </Card>

        <Card className="bg-paper p-4">
          <div className="text-xs text-muted font-medium">60-Day Renewal Notice</div>
          <div className="text-2xl font-bold font-mono-numbers text-ink mt-1">
            {loading ? '…' : windowCounts.window60}
          </div>
          <div className="text-xs text-muted mt-1">Renewal request expected</div>
        </Card>

        <Card className="bg-paper p-4">
          <div className="text-xs text-warning-fg font-medium">30-Day Critical Window</div>
          <div className="text-2xl font-bold font-mono-numbers text-warning mt-1">
            {loading ? '…' : windowCounts.window30}
          </div>
          <div className="text-xs text-warning-fg mt-1">Action required before expiry</div>
        </Card>

        <Card className="bg-paper p-4">
          <div className="text-xs text-error-fg font-medium">Matured Deposits</div>
          <div className="text-2xl font-bold font-mono-numbers text-error mt-1">
            {loading ? '…' : windowCounts.matured}
          </div>
          <div className="text-xs text-error-fg mt-1">Eligible for release or renewal</div>
        </Card>
      </div>

      {/* Upcoming Expiries Schedule */}
      <Card className="bg-paper p-0 overflow-hidden">
        <CardHeader className="p-4 border-b border-rule">
          <div className="flex items-center gap-2">
            <CalendarIcon className="w-4 h-4 text-ink" aria-hidden="true" />
            <CardTitle>Maturity Schedule & Surveillance Register ({currentMonth})</CardTitle>
          </div>
          <span className="text-xs text-muted font-mono">
            {instruments.length} active registered instruments
          </span>
        </CardHeader>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-rule bg-paper-2 text-muted font-medium">
                <th className="p-3">Instrument Number</th>
                <th className="p-3">Issuing Bank</th>
                <th className="p-3 text-right">Principal</th>
                <th className="p-3">Maturity Date</th>
                <th className="p-3">Lifecycle State</th>
                <th className="p-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {loading ? (
                <tr>
                  <td colSpan={6} className="p-6 text-center text-muted">
                    Loading surveillance calendar…
                  </td>
                </tr>
              ) : maturingItems.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-6 text-center text-muted">
                    No maturing instruments found in current surveillance cycle.
                  </td>
                </tr>
              ) : (
                maturingItems.map((item) => (
                  <tr key={item.id} className="hover:bg-paper-2 transition-colors">
                    <td className="p-3 font-mono-numbers font-medium text-ink">
                      <Link to={`/cases/${item.id}`} className="hover:underline">
                        {item.number || `Instrument #${item.id}`}
                      </Link>
                      <div className="text-xs text-muted">Institution #{item.institution_id}</div>
                    </td>
                    <td className="p-3 text-ink-2">
                      <div>{item.bank || 'Simulated Bank'}</div>
                      <div className="text-xs text-muted">{item.branch || '-'}</div>
                    </td>
                    <td className="p-3 text-right font-mono-numbers font-bold text-ink">
                      {formatPaiseToRupees(item.principal)}
                    </td>
                    <td className="p-3 font-mono-numbers text-ink font-semibold">
                      {formatDate(item.maturity_date)}
                    </td>
                    <td className="p-3">
                      <StatusPill status={item.lifecycle_status || 'active'} />
                    </td>
                    <td className="p-3 text-right">
                      <Link
                        to={`/cases/${item.id}`}
                        className="px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink"
                      >
                        Inspect
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Surveillance Alerts Ledger */}
      {alerts.length > 0 && (
        <Card className="bg-paper p-4 space-y-3">
          <div className="flex items-center gap-2 pb-2 border-b border-rule">
            <Clock className="w-4 h-4 text-warning" />
            <h3 className="text-xs font-bold text-ink uppercase tracking-wide">
              Recent Automated Surveillance Alerts ({alerts.length})
            </h3>
          </div>
          <div className="divide-y divide-rule text-xs">
            {alerts.slice(0, 5).map((a) => (
              <div key={a.id} className="py-2.5 flex items-center justify-between">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-ink">{a.kind}</span>
                    <StatusPill status={a.severity} label={a.severity} />
                  </div>
                  <p className="text-xs text-muted">{a.message}</p>
                </div>
                <div className="text-right font-mono text-[11px] text-muted">
                  Due: {formatDate(a.due_date)}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
