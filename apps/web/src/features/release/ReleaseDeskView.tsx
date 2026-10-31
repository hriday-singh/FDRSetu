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
      setDispatchStatus(`Failed to load release desk: ${err instanceof Error ? err.message : 'Unknown error'}`)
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
        setDispatchStatus(`Failed to load release desk: ${err instanceof Error ? err.message : 'Unknown error'}`)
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
      setDispatchStatus(`Dispatch failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
    } finally {
      setInProgress(false)
    }
  }

  const handleReplay = async () => {
    if (!caseDetail) return
    setInProgress(true)
    try {
      const res = await api.replayReleaseInstruction(caseDetail.case.id)
      setDispatchStatus(`Replay executed: ${String(res.status || 'acknowledged')}`)
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Replay failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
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
        'Approval officer confirmed all bureau clearances and penalty proofs.'
      )
      setDispatchStatus('Release case approved successfully by approving checker.')
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Approval failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
    } finally {
      setInProgress(false)
    }
  }

  const handleRunPrechecks = async () => {
    if (!caseDetail) return
    setInProgress(true)
    try {
      await api.runReleasePrechecks(caseDetail.case.id)
      setDispatchStatus('Automated pre-checks evaluated: lock-in, tenure, and encumbrance verified.')
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Pre-checks failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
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
        remarks: `Statutory clearance granted by ${unit.toUpperCase()} desk.`,
      })
      setDispatchStatus(`Clearance recorded for unit: ${unit.toUpperCase()}`)
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Clearance failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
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
      setDispatchStatus('Approval Bureau NOC order issued successfully.')
      await reloadCases()
    } catch (err: unknown) {
      setDispatchStatus(`Order issuance failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
    } finally {
      setInProgress(false)
    }
  }

  if (loading && !caseDetail) {
    return (
      <div className="py-20 text-center text-xs text-muted">
        Loading release desk cases…
      </div>
    )
  }

  if (!caseDetail) {
    return (
      <div className="py-20 text-center text-xs text-muted">
        No release requests found in the desk.
      </div>
    )
  }

  const { case: rc, instrument: inst, clearances, orders, required_units } = caseDetail
  const isApprover = user?.role === 'approver' || user?.role === 'admin' || user?.role === 'approval_bureau' || user?.role === 'council'
  const isPreparer = user?.id !== undefined && user?.id === rc.prepared_by
  const netAmount = rc.balance_amount !== null && rc.balance_amount !== undefined ? rc.balance_amount : inst.principal
  const orderRef = orders.length > 0 ? orders[0].reference : 'AICTE/FD/REL/PENDING'
  const clearedUnits = new Set(clearances.map((c) => c.unit))
  const pendingUnits = (required_units.length > 0 ? required_units : ['pgrc', 'vigilance', 'grant_bureau']).filter((u) => !clearedUnits.has(u))

  return (
    <div className="space-y-6">
      {/* Title & Case Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-3 border-b border-rule gap-3">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-xl font-bold tracking-tight text-ink font-display">
              Statutory Release Desk: Release Case #{rc.id}
            </h1>
            <StatusPill status={rc.status} />
          </div>
          <p className="text-xs text-muted mt-0.5">
            Target Instrument #{inst.id} ({inst.number || 'No FDR Number'}) · Bank: {inst.bank || 'Simulated Bank'}
          </p>
        </div>

        <div className="text-right">
          <span className="text-xs text-muted block">Net Release Amount</span>
          <span className="text-xl font-bold font-mono-numbers text-ink">
            {formatPaiseToRupees(netAmount)}
          </span>
        </div>
      </div>

      {cases.length > 1 && (
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="text-muted shrink-0">Switch Case:</span>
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
              #{c.id} ({c.status})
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
            <CardTitle>1. Statutory Pre-Checks and Penalty Proofs</CardTitle>
            <span className="text-xs text-muted block mt-0.5">
              {rc.precheck_json && rc.precheck_json.length > 0
                ? `${rc.precheck_json.length} pre-checks evaluated`
                : rc.status === 'requested'
                  ? 'Awaiting automated pre-checks verification'
                  : 'Pre-checks verified'}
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
              Run Automated Pre-checks
            </button>
          )}
        </CardHeader>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div className="p-3 bg-paper-2 rounded-input border border-rule">
            <span className="text-muted block text-xs">Embezzlement Matter:</span>
            <span className={`font-semibold ${rc.embezzlement_matter ? 'text-danger' : 'text-success'}`}>
              {rc.embezzlement_matter ? 'Barred: Ongoing Matter' : 'None Reported'}
            </span>
            <p className="text-xs text-muted mt-1">Checked per Section 12 statutory release constraints.</p>
          </div>

          <div className="p-3 bg-paper-2 rounded-input border border-rule">
            <span className="text-muted block text-xs">Premature Penalty Amount:</span>
            <span className="font-mono-numbers font-bold text-ink">
              {rc.penalty_amount ? formatPaiseToRupees(rc.penalty_amount) : '₹ 0.00'}
            </span>
            <p className="text-xs text-muted mt-1">Calculated according to tenure completion and rule schedule.</p>
          </div>

          <div className="p-3 bg-paper-2 rounded-input border border-rule">
            <span className="text-muted block text-xs">Net Payable Principal:</span>
            <span className="font-mono-numbers font-bold text-ink">
              {formatPaiseToRupees(netAmount)}
            </span>
            <p className="text-xs text-muted mt-1">Payable after deduction of premature holding penalties.</p>
          </div>
        </div>
      </Card>

      {/* 2. Multi-Bureau Clearances */}
      <Card className="bg-paper">
        <CardHeader>
          <CardTitle>2. Multi-Bureau Clearance Records</CardTitle>
          <span className="text-xs text-muted">
            {clearances.length} of {required_units.length || 3} Units Signed Off
          </span>
        </CardHeader>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-rule text-muted font-medium">
                <th className="pb-2">Bureau / Cell</th>
                <th className="pb-2">Status</th>
                <th className="pb-2">Cleared By</th>
                <th className="pb-2">Date</th>
                <th className="pb-2">Remarks</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {clearances.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-4 text-center text-muted">
                    No clearances recorded yet for this release case.
                  </td>
                </tr>
              ) : (
                clearances.map((c) => (
                  <tr key={c.id}>
                    <td className="py-2.5 font-semibold text-ink">{c.unit}</td>
                    <td className="py-2.5">
                      <StatusPill status={c.outcome === 'cleared' ? 'active' : 'discrepant'} label={c.outcome} />
                    </td>
                    <td className="py-2.5 text-ink-2">Officer #{c.signed_by}</td>
                    <td className="py-2.5 font-mono-numbers text-muted">{formatDate(c.signed_at)}</td>
                    <td className="py-2.5 text-ink-2">{c.remarks || 'Clearance confirmed.'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {pendingUnits.length > 0 && (
          <div className="p-3 bg-paper-2 rounded-input border border-rule mt-3 flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs text-muted font-medium">
              Required Desk Clearances ({pendingUnits.map((u) => u.toUpperCase()).join(', ')}):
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
                  Sign Off {unit.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
        )}
      </Card>

      {/* 3. Generated NOC Record */}
      <Card className="bg-paper">
        <CardHeader>
          <CardTitle>3. Approval Bureau Release Order / NOC</CardTitle>
          <span className="text-xs text-muted font-mono-numbers">Ref: {orderRef}</span>
        </CardHeader>
        <div className="p-3 bg-paper-2 rounded-input border border-rule flex flex-col sm:flex-row sm:items-center justify-between text-xs gap-3">
          <div>
            <div className="font-semibold text-ink font-mono-numbers">
              {orders.length > 0 ? `aicte_${orders[0].type}_${orders[0].reference}.pdf` : 'Order generation pending'}
            </div>
            <p className="text-xs text-muted mt-0.5">
              Official order authorizing the bank to discharge lien and release principal deposit.
            </p>
          </div>
          {orders.length > 0 ? (
            <button
              type="button"
              onClick={() => alert(`Official Release Order: ${orders[0].reference} issued.`)}
              className="px-3 py-1.5 rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink font-medium focus-visible:outline-2 focus-visible:outline-accent transition-colors shrink-0 flex items-center gap-1.5"
            >
              <FileCheck className="w-3.5 h-3.5" aria-hidden="true" />
              Download Order PDF
            </button>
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
              Issue Sanction Order / NOC
            </button>
          )}
        </div>
      </Card>

      {/* 4. Dual-Approver Sign-off & SimBank Dispatch */}
      <Card className="border-rule bg-paper">
        <CardHeader>
          <CardTitle>4. Dual-Approver Sign-off and SimBank Instruction Protocol</CardTitle>
          <span className="text-xs text-accent font-medium">Ed25519 Signed Dispatch</span>
        </CardHeader>

        <div className="space-y-4 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <span className="text-muted block text-xs">Scrutiny Preparer (Maker):</span>
              <span className="font-medium text-ink">
                {rc.prepared_by ? `Officer #${rc.prepared_by}` : 'Pending assignment'}
              </span>
            </div>
            <div>
              <span className="text-muted block text-xs">Final Approving Authority (Checker):</span>
              <span className="font-medium text-ink">
                {rc.approved_by ? `Officer #${rc.approved_by} (Approved)` : isApprover ? user?.name : 'Awaiting Approver Sign-off'}
              </span>
            </div>
          </div>

          {/* Dual-Approver Rule Notice */}
          {isPreparer && (
            <div className="p-3 bg-warning-bg border border-warning-border rounded-input text-warning-fg text-xs flex items-center gap-2">
              <Lock className="w-4 h-4 text-warning shrink-0" aria-hidden="true" />
              <span>
                Dual-approver rule enforced: As the scrutiny preparer, you cannot sign the final release instruction.
              </span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between pt-2 gap-3">
            <span className="text-muted text-xs">
              Instruction Protocol: SimBank Node at http://localhost:8001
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
                  Approve Release
                </button>
              )}

              {rc.instruction_id && (
                <button
                  type="button"
                  disabled={inProgress}
                  onClick={handleReplay}
                  className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink focus-visible:outline-2 focus-visible:outline-accent"
                  title="Verify idempotent replay handling"
                >
                  <RotateCw className="w-3.5 h-3.5" aria-hidden="true" />
                  Replay Instruction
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
                {inProgress ? 'Transmitting…' : rc.status === 'released' ? 'Instruction Dispatched' : 'Sign and Transmit to Bank'}
              </button>
            </div>
          </div>
        </div>
      </Card>
    </div>
  )
}
