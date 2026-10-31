import React, { useState, useEffect, useCallback } from 'react'
import {
  CheckCircle2,
  Send,
  Lock,
  RotateCw,
  FileCheck,
} from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { api } from '@/api/client'
import type { ReleaseItem, ReleaseCase } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { formatPaiseToRupees, formatDate } from '@/lib/utils'
import { label } from '@/lib/labels'

export const ReleaseDeskView: React.FC = () => {
  const { user } = useAuth()
  const [cases, setCases] = useState<ReleaseItem[]>([])
  const [selectedCaseId, setSelectedCaseId] = useState<number | null>(null)
  const [caseDetail, setCaseDetail] = useState<ReleaseCase | null>(null)
  const [dispatchStatus, setDispatchStatus] = useState<string | null>(null)
  const [inProgress, setInProgress] = useState(false)
  const [loading, setLoading] = useState(true)

  const reloadCases = useCallback(async () => {
    try {
      const data = await api.getReleaseCases({ limit: 50 })
      setCases(data.items || [])
      if (data.items && data.items.length > 0) {
        const targetId = selectedCaseId || data.items[0].id
        setSelectedCaseId(targetId)
        const detail = await api.getReleaseCase(targetId)
        setCaseDetail(detail)
      }
    } catch (err: unknown) {
      setDispatchStatus(`Could not load releases: ${err instanceof Error ? err.message : 'please try again'}`)
    } finally {
      setLoading(false)
    }
  }, [selectedCaseId])

  useEffect(() => {
    let ignore = false
    void api.getReleaseCases({ limit: 50 }).then(async (data) => {
      if (ignore) return
      setCases(data.items || [])
      if (data.items && data.items.length > 0) {
        const targetId = selectedCaseId || data.items[0].id
        setSelectedCaseId(targetId)
        const detail = await api.getReleaseCase(targetId)
        if (!ignore) setCaseDetail(detail)
      }
      setLoading(false)
    }).catch((err: unknown) => {
      if (!ignore) {
        setDispatchStatus(`Could not load releases: ${err instanceof Error ? err.message : 'please try again'}`)
        setLoading(false)
      }
    })
    return () => {
      ignore = true
    }
  }, [selectedCaseId])

  const handleSelectCase = async (id: number) => {
    setSelectedCaseId(id)
    try {
      setLoading(true)
      const detail = await api.getReleaseCase(id)
      setCaseDetail(detail)
    } finally {
      setLoading(false)
    }
  }

  const handleDispatch = async () => {
    if (!caseDetail) return
    setInProgress(true)
    try {
      const res = await api.dispatchReleaseInstruction(caseDetail.case.id)
      setDispatchStatus(res.message)
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Could not send to the bank: ${err instanceof Error ? err.message : 'please try again'}`)
    } finally {
      setInProgress(false)
    }
  }

  const handleApprove = async () => {
    if (!caseDetail) return
    setInProgress(true)
    try {
      await api.approveRelease(
        caseDetail.case.id,
        'Clearances and penalty checked'
      )
      setDispatchStatus('Release approved.')
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Approval failed: ${err instanceof Error ? err.message : 'please try again'}`)
    } finally {
      setInProgress(false)
    }
  }

  const handleRunPrechecks = async () => {
    if (!caseDetail) return
    setInProgress(true)
    try {
      await api.runReleasePrechecks(caseDetail.case.id)
      setDispatchStatus('Checks done.')
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Checks failed: ${err instanceof Error ? err.message : 'please try again'}`)
    } finally {
      setInProgress(false)
    }
  }

  const handleSignClearance = async (unit: string) => {
    if (!caseDetail) return
    setInProgress(true)
    try {
      await api.recordClearance(caseDetail.case.id, {
        unit,
        outcome: 'cleared',
        remarks: `Cleared by ${label(unit)}`,
      })
      setDispatchStatus(`Clearance recorded: ${label(unit)}`)
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Clearance failed: ${err instanceof Error ? err.message : 'please try again'}`)
    } finally {
      setInProgress(false)
    }
  }

  const handleIssueOrder = async () => {
    if (!caseDetail) return
    setInProgress(true)
    try {
      await api.recordOrder(caseDetail.case.id, {
        type: 'noc',
        reference: `AICTE-NOC-2026-${String(caseDetail.case.id).padStart(4, '0')}`,
        date: new Date().toISOString().split('T')[0],
      })
      setDispatchStatus('Release order issued.')
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Could not issue the order: ${err instanceof Error ? err.message : 'please try again'}`)
    } finally {
      setInProgress(false)
    }
  }

  if (loading && !caseDetail) {
    return (
      <div className="py-20 text-center text-xs text-muted">
        Loading…
      </div>
    )
  }

  if (!caseDetail) {
    return (
      <div className="py-20 text-center text-xs text-muted">
        No release requests yet.
      </div>
    )
  }

  const { case: rc, instrument: inst, clearances, orders, required_units } = caseDetail
  const isApprover = user?.role === 'approver' || user?.role === 'admin' || user?.role === 'approval_bureau' || user?.role === 'council'
  const isPreparer = user?.id !== undefined && user?.id === rc.prepared_by
  const netAmount = rc.balance_amount !== null && rc.balance_amount !== undefined ? rc.balance_amount : inst.principal
  const orderRef = orders.length > 0 ? orders[0].reference : 'not issued yet'
  const clearedUnits = new Set(clearances.map((c) => c.unit))
  const pendingUnits = (required_units.length > 0 ? required_units : ['pgrc', 'vigilance', 'grant_bureau']).filter((u) => !clearedUnits.has(u))

  return (
    <div className="space-y-6">
      {/* Title & Case Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-3 border-b border-rule gap-3">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-xl font-bold tracking-tight text-ink font-display">
              Release of {inst.number || `deposit ${inst.id}`}
            </h1>
            <StatusPill status={rc.status} />
          </div>
          <p className="text-xs text-muted mt-0.5">
            {inst.bank}{inst.branch ? `, ${inst.branch}` : ''}
          </p>
        </div>

        <div className="text-right">
          <span className="text-xs text-muted block">Amount to release</span>
          <span className="text-xl font-bold font-mono-numbers text-ink">
            {formatPaiseToRupees(netAmount)}
          </span>
        </div>
      </div>

      {cases.length > 1 && (
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="text-muted shrink-0">Other requests:</span>
          {cases.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => handleSelectCase(c.id)}
              className={`px-2.5 py-1 rounded-input border transition-colors ${
                c.id === rc.id
                  ? 'border-accent bg-accent-wash text-ink font-semibold'
                  : 'border-rule bg-paper text-muted hover:text-ink'
              }`}
            >
              Request {c.id} · {label(c.status)}
            </button>
          ))}
        </div>
      )}

      {dispatchStatus && (
        <div className="p-3 bg-info-bg border border-info-border text-info-fg text-xs rounded-input flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-info" aria-hidden="true" />
            <span>{dispatchStatus}</span>
          </div>
          <button
            type="button"
            onClick={() => setDispatchStatus(null)}
            className="font-semibold text-info hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* 1. Pre-checks and Penalty Calculation */}
      <Card className="space-y-3 bg-paper">
        <CardHeader className="flex flex-row items-center justify-between pb-2">
          <div>
            <CardTitle>1. Checks</CardTitle>
            <span className="text-xs text-muted block mt-0.5">
              {rc.precheck_json && rc.precheck_json.length > 0
                ? 'Checks done'
                : rc.status === 'requested'
                  ? 'Not checked yet'
                  : 'Checks done'}
            </span>
          </div>
          {rc.status === 'requested' && (
            <button
              type="button"
              disabled={inProgress}
              onClick={handleRunPrechecks}
              className="px-3 py-1.5 rounded-input bg-accent text-accent-ink hover:opacity-90 font-medium text-xs flex items-center gap-1.5 transition-colors shadow-key-accent"
            >
              <RotateCw className={`w-3.5 h-3.5 ${inProgress ? 'animate-spin' : ''}`} aria-hidden="true" />
              Run checks
            </button>
          )}
        </CardHeader>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div className="p-3 bg-paper-2 rounded-input border border-rule">
            <span className="text-muted block text-xs">Inquiry or court case</span>
            <span className={`font-semibold ${rc.embezzlement_matter ? 'text-error' : 'text-success'}`}>
              {rc.embezzlement_matter ? 'Yes, release on hold' : 'None'}
            </span>
          </div>

          <div className="p-3 bg-paper-2 rounded-input border border-rule">
            <span className="text-muted block text-xs">Penalty for early release</span>
            <span className="font-mono-numbers font-bold text-ink">
              {rc.penalty_amount ? formatPaiseToRupees(rc.penalty_amount) : '₹ 0'}
            </span>
            <p className="text-xs text-muted mt-1">Only if released before 10 years.</p>
          </div>

          <div className="p-3 bg-paper-2 rounded-input border border-rule">
            <span className="text-muted block text-xs">Amount to release</span>
            <span className="font-mono-numbers font-bold text-ink">
              {formatPaiseToRupees(netAmount)}
            </span>
            <p className="text-xs text-muted mt-1">After any penalty.</p>
          </div>
        </div>
      </Card>

      {/* 2. Multi-Bureau Clearances */}
      <Card className="bg-paper">
        <CardHeader>
          <CardTitle>2. Clearances from other units</CardTitle>
          <span className="text-xs text-muted">
            {clearances.length} of {required_units.length || 3} done
          </span>
        </CardHeader>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-rule text-muted font-medium">
                <th className="pb-2">Unit</th>
                <th className="pb-2">Status</th>
                <th className="pb-2">Date</th>
                <th className="pb-2">Remarks</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {clearances.length === 0 ? (
                <tr>
                  <td colSpan={4} className="py-4 text-center text-muted">
                    No clearances yet.
                  </td>
                </tr>
              ) : (
                clearances.map((c) => (
                  <tr key={c.id}>
                    <td className="py-2.5 font-semibold text-ink">{label(c.unit)}</td>
                    <td className="py-2.5">
                      <StatusPill status={c.outcome === 'cleared' ? 'approved' : 'objection'} label={c.outcome === 'cleared' ? 'Cleared' : 'Objection'} />
                    </td>
                    <td className="py-2.5 font-mono-numbers text-muted">{formatDate(c.signed_at)}</td>
                    <td className="py-2.5 text-ink-2">{c.remarks || '-'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {pendingUnits.length > 0 && (
          <div className="p-3 bg-paper-2 rounded-input border border-rule mt-3 flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs text-muted font-medium">
              Still needed:
            </span>
            <div className="flex items-center gap-2">
              {pendingUnits.map((unit) => (
                <button
                  key={unit}
                  type="button"
                  disabled={inProgress}
                  onClick={() => handleSignClearance(unit)}
                  className="px-2.5 py-1 rounded-input border border-accent bg-paper hover:bg-paper-2 text-accent text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-accent"
                >
                  Record clearance: {label(unit)}
                </button>
              ))}
            </div>
          </div>
        )}
      </Card>

      {/* 3. Generated NOC Record */}
      <Card className="bg-paper">
        <CardHeader>
          <CardTitle>3. Release order</CardTitle>
          <span className="text-xs text-muted">Reference: {orderRef}</span>
        </CardHeader>
        <div className="p-3 bg-paper-2 rounded-input border border-rule flex flex-col sm:flex-row sm:items-center justify-between text-xs gap-3">
          <div>
            <div className="font-semibold text-ink font-mono-numbers">
              {orders.length > 0 ? `Order ${orders[0].reference}` : 'No order yet'}
            </div>
            <p className="text-xs text-muted mt-0.5">
              Tells the bank AICTE no longer needs the lien, so the deposit can be released.
            </p>
          </div>
          {orders.length > 0 ? (
            <span className="text-success-fg font-medium shrink-0">Issued</span>
          ) : (
            <button
              type="button"
              disabled={inProgress || pendingUnits.length > 0}
              onClick={handleIssueOrder}
              className={`px-3 py-1.5 rounded-input text-xs font-medium transition-colors shrink-0 flex items-center gap-1.5 ${
                pendingUnits.length > 0
                  ? 'bg-paper-3 text-muted cursor-not-allowed border border-rule'
                  : 'bg-accent text-accent-ink hover:opacity-90 shadow-key-accent'
              }`}
            >
              <FileCheck className="w-3.5 h-3.5" aria-hidden="true" />
              Issue release order
            </button>
          )}
        </div>
      </Card>

      {/* 4. Dual-Approver Sign-off & SimBank Dispatch */}
      <Card className="border-rule bg-paper">
        <CardHeader>
          <CardTitle>4. Approve and send to the bank</CardTitle>
        </CardHeader>

        <div className="space-y-4 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <span className="text-muted block text-xs">Prepared</span>
              <span className="font-medium text-ink">
                {rc.prepared_by ? 'Yes' : 'Not yet'}
              </span>
            </div>
            <div>
              <span className="text-muted block text-xs">Approved</span>
              <span className="font-medium text-ink">
                {rc.approved_by ? 'Yes' : 'Not yet'}
              </span>
            </div>
          </div>

          {/* Dual-Approver Rule Notice */}
          {isPreparer && (
            <div className="p-3 bg-warning-bg border border-warning-border rounded-input text-warning-fg text-xs flex items-center gap-2">
              <Lock className="w-4 h-4 text-warning shrink-0" aria-hidden="true" />
              <span>
                You prepared this release, so another officer has to approve it and send it to the bank.
              </span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between pt-2 gap-3">
            <span className="text-muted text-xs">
              The bank is told only after approval.
            </span>

            <div className="flex items-center gap-2">
              {!rc.approved_by && isApprover && !isPreparer && (
                <button
                  type="button"
                  disabled={inProgress}
                  onClick={handleApprove}
                  className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-medium rounded-input border border-accent bg-paper hover:bg-paper-2 text-accent focus-visible:outline-2 focus-visible:outline-accent"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
                  Approve
                </button>
              )}

              <button
                type="button"
                disabled={isPreparer || inProgress || rc.status === 'released'}
                onClick={handleDispatch}
                className={`inline-flex items-center gap-1.5 px-4 py-2 text-xs font-medium rounded-input transition-colors focus-visible:outline-2 focus-visible:outline-accent ${
                  isPreparer || rc.status === 'released'
                    ? 'bg-paper-3 text-muted cursor-not-allowed'
                    : 'bg-accent text-accent-ink hover:opacity-90 shadow-key-accent'
                }`}
              >
                <Send className="w-3.5 h-3.5" aria-hidden="true" />
                {inProgress ? 'Sending…' : rc.status === 'released' ? 'Sent to bank' : 'Send to bank'}
              </button>
            </div>
          </div>
        </div>
      </Card>
    </div>
  )
}
