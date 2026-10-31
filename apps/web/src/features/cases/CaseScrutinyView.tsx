import React, { useState, useEffect, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  AlertTriangle,
  Key,
  CheckCircle2,
  ArrowLeft,
  Edit3,
  XCircle,
} from 'lucide-react'
import { api } from '@/api/client'
import type { CaseDetail, FieldExtract } from '@/api/types'
import { EvidenceCanvas, type BoundingBox } from '@/components/ui/EvidenceCanvas'
import { StatusPill } from '@/components/ui/StatusPill'
import { TenureIndicator } from '@/components/ui/TenureIndicator'
import { ReasonModal } from '@/components/ui/ReasonModal'
import { formatDate, formatFieldValue, formatPaiseToRupees } from '@/lib/utils'
import { depositStatus, label } from '@/lib/labels'

export const CaseScrutinyView: React.FC = () => {
  const { id = '1' } = useParams<{ id: string }>()
  const [caseData, setCaseData] = useState<CaseDetail | null>(null)
  const [activeBoxId, setActiveBoxId] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'fields' | 'checks' | 'letter' | 'seal' | 'audit'>('fields')
  const [fixModalOpen, setFixModalOpen] = useState(false)
  const [targetField, setTargetField] = useState<FieldExtract | null>(null)
  const [correctedValueInput, setCorrectedValueInput] = useState('')
  const [decisionNotice, setDecisionNotice] = useState<string | null>(null)
  const [actionInProgress, setActionInProgress] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const reloadCase = useCallback(async () => {
    try {
      const data = await api.getCaseDetail(id)
      setCaseData(data)
      setErrorMessage(null)
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : 'Access denied or case not found.')
    }
  }, [id])

  useEffect(() => {
    let ignore = false
    void api.getCaseDetail(id).then((data) => {
      if (!ignore) {
        setCaseData(data)
        setErrorMessage(null)
      }
    }).catch((err: unknown) => {
      if (!ignore) {
        setErrorMessage(err instanceof Error ? err.message : 'Access denied or case not found.')
      }
    })
    return () => {
      ignore = true
    }
  }, [id])

  if (errorMessage) {
    return (
      <div className="py-20 text-center max-w-md mx-auto space-y-4">
        <div className="p-4 rounded-card border border-error-border bg-error-bg text-error-fg text-sm font-medium">
          {errorMessage}
        </div>
        <Link
          to="/instruments"
          className="inline-flex items-center px-3.5 py-1.5 rounded-input bg-accent text-accent-ink text-xs font-medium hover:bg-accent/90 transition-colors"
        >
          See all deposits
        </Link>
      </div>
    )
  }

  if (!caseData) {
    return (
      <div className="py-20 text-center text-sm text-muted">
        Loading…
      </div>
    )
  }

  const inst = caseData.instrument
  const priorityReasons = (inst.priority_reasons || []).map((r) => {
    if (typeof r === 'object' && r !== null) {
      const rec = r as Record<string, unknown>
      return String(rec.message || rec.reason || rec.rule_id || JSON.stringify(r))
    }
    return String(r)
  })

  const boundingBoxes: BoundingBox[] = caseData.fields.map((f) => {
    const rawBox = f.box && f.box.length === 4 ? f.box : [10, 10, 80, 5]
    const conf = Math.round(f.confidence <= 1 ? f.confidence * 100 : f.confidence)
    return {
      id: String(f.id),
      fieldName: f.field_name,
      box: [rawBox[0], rawBox[1], rawBox[2], rawBox[3]],
      confidence: conf,
      hasMismatch: f.review_status === 'discrepant',
      extractedValue: f.raw_text || f.value || '',
    }
  })

  const handleOpenFix = (field: FieldExtract) => {
    setTargetField(field)
    setCorrectedValueInput(field.corrected_value || field.raw_text || field.value || '')
    setFixModalOpen(true)
  }

  const handleConfirmFix = async (category: string, notes: string) => {
    if (!targetField) return
    try {
      setActionInProgress(true)
      await api.correctCaseField(
        inst.id,
        targetField.field_name,
        correctedValueInput,
        notes ? `${category}: ${notes}` : category,
        targetField.document_id
      )
      await reloadCase()
      setFixModalOpen(false)
      setDecisionNotice(`${label(targetField.field_name)} corrected.`)
    } catch (err: unknown) {
      setDecisionNotice(`Failed to correct field: ${err instanceof Error ? err.message : 'Unknown error'}`)
    } finally {
      setActionInProgress(false)
    }
  }

  const handleDecision = async (decision: 'accept' | 'return') => {
    try {
      setActionInProgress(true)
      await api.submitCaseDecision(
        inst.id,
        decision,
        decision === 'accept' ? 'Accepted after scrutiny' : 'Sent back to the institution for correction'
      )
      await reloadCase()
      setDecisionNotice(`Decision saved: ${label(decision)}.`)
    } catch (err: unknown) {
      setDecisionNotice(`Could not save the decision: ${err instanceof Error ? err.message : 'please try again'}`)
    } finally {
      setActionInProgress(false)
    }
  }

  const hasLowConfidenceFields = caseData.fields.some((f) => {
    const conf = f.confidence <= 1 ? f.confidence * 100 : f.confidence
    return conf < 85 && !f.corrected_value
  })

  const docTitle = caseData.documents[0]?.filename || `Document #${inst.id}`

  return (
    <div className="space-y-4">
      {/* Top Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-3 border-b border-rule gap-3">
        <div className="flex items-center gap-3">
          <Link
            to="/queues/needs-review"
            className="p-1 rounded-input text-muted hover:text-ink hover:bg-paper-2 transition-colors focus-visible:outline-2 focus-visible:outline-accent"
            aria-label="Back to review queue"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
          </Link>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-base font-bold font-mono-numbers text-ink font-display">
                Deposit {inst.number || inst.id}
              </h1>
              {inst.review_priority && (
                <StatusPill status={inst.review_priority} label={`${label(inst.review_priority)} priority`} />
              )}
              <StatusPill status={depositStatus(inst)} />
              <StatusPill status={inst.confirmation_status} />
            </div>
            <p className="text-xs text-muted mt-0.5">
              {label(inst.route)} · {inst.bank || 'Bank not given'}{inst.branch ? `, ${inst.branch}` : ''}
            </p>
          </div>
        </div>

        {/* Action Status Summary */}
        <div className="flex items-center gap-3 text-xs">
          <div className="text-right">
            <span className="text-muted block text-xs">Amount</span>
            <span className="font-mono-numbers font-bold text-ink">
              {formatPaiseToRupees(inst.principal)}
            </span>
          </div>
          <div className="h-6 w-px bg-rule" />
          <TenureIndicator
            issueDate={inst.issue_date}
            maturityDate={inst.maturity_date}
            isCompact={true}
          />
        </div>
      </div>

      {decisionNotice && (
        <div className="p-3 bg-success-bg border border-success-border text-success-fg text-xs rounded-input flex items-center justify-between">
          <span>{decisionNotice}</span>
          <button
            type="button"
            onClick={() => setDecisionNotice(null)}
            className="font-semibold text-success hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Flag Summary Banner */}
      {priorityReasons.length > 0 && (
        <div className="p-3 bg-warning-bg border border-warning-border rounded-input text-xs text-warning-fg">
          <div className="flex items-center gap-1.5 font-semibold mb-1">
            <AlertTriangle className="w-3.5 h-3.5 text-warning" aria-hidden="true" />
            <span>Things to check</span>
          </div>
          <ul className="list-disc pl-5 space-y-0.5 text-xs text-warning-fg">
            {priorityReasons.map((reason, idx) => (
              <li key={idx}>{reason}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Main Dual-Pane Scrutiny Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 min-h-[700px]">
        {/* Left Pane: Evidence Viewer Canvas (7 cols on desktop) */}
        <div className="lg:col-span-7 h-full">
          <EvidenceCanvas
            documentId={caseData.documents[0]?.id}
            documentTitle={docTitle}
            totalPages={caseData.documents[0]?.pages || 1}
            boxes={boundingBoxes}
            activeBoxId={activeBoxId}
            onBoxSelect={(boxId) => {
              setActiveBoxId(boxId)
              setActiveTab('fields')
            }}
          />
        </div>

        {/* Right Pane: Scrutiny Tabs & Maker-Checker Console (5 cols on desktop) */}
        <div className="lg:col-span-5 flex flex-col h-full bg-paper rounded-card border border-rule overflow-hidden shadow-card">
          {/* Tab Navigation Header */}
          <div className="flex items-center border-b border-rule bg-paper-2 text-xs font-medium select-none overflow-x-auto">
            <button
              type="button"
              onClick={() => setActiveTab('fields')}
              className={`px-3 py-2.5 border-b-2 transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-accent ${
                activeTab === 'fields'
                  ? 'border-accent text-ink bg-paper font-semibold'
                  : 'border-transparent text-muted hover:text-ink'
              }`}
            >
              Details read ({caseData.fields.length})
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('checks')}
              className={`px-3 py-2.5 border-b-2 transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-accent ${
                activeTab === 'checks'
                  ? 'border-accent text-ink bg-paper font-semibold'
                  : 'border-transparent text-muted hover:text-ink'
              }`}
            >
              Rule checks ({caseData.checks.length})
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('letter')}
              className={`px-3 py-2.5 border-b-2 transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-accent ${
                activeTab === 'letter'
                  ? 'border-accent text-ink bg-paper font-semibold'
                  : 'border-transparent text-muted hover:text-ink'
              }`}
            >
              Bank letter ({caseData.letter_results.length})
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('seal')}
              className={`px-3 py-2.5 border-b-2 transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-accent ${
                activeTab === 'seal'
                  ? 'border-accent text-ink bg-paper font-semibold'
                  : 'border-transparent text-muted hover:text-ink'
              }`}
            >
              Bank certificate
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('audit')}
              className={`px-3 py-2.5 border-b-2 transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-accent ${
                activeTab === 'audit'
                  ? 'border-accent text-ink bg-paper font-semibold'
                  : 'border-transparent text-muted hover:text-ink'
              }`}
            >
              Audit Log
            </button>
          </div>

          {/* Tab Content Body */}
          <div className="flex-1 overflow-y-auto p-4">
            {/* TAB 1: EXTRACTED FIELDS COMPARISON */}
            {activeTab === 'fields' && (
              <div className="space-y-3">
                <div className="text-xs text-muted">
                  What the system read from the documents. Click a row to see where it is on the page.
                </div>

                <div className="space-y-2">
                  {caseData.fields.map((f) => {
                    const isSelected = String(f.id) === activeBoxId
                    const conf = Math.round(f.confidence <= 1 ? f.confidence * 100 : f.confidence)
                    const isLow = conf < 85 && !f.corrected_value

                    return (
                      <div
                        key={f.id}
                        onClick={() => setActiveBoxId(String(f.id))}
                        className={`p-2.5 rounded-input border text-xs cursor-pointer transition-colors ${
                          isSelected
                            ? 'border-accent bg-accent-wash'
                            : isLow
                            ? 'border-warning-border bg-warning-bg'
                            : 'border-rule hover:border-rule-2 bg-paper'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-semibold text-ink">{label(f.field_name)}</span>
                          <div className="flex items-center gap-1.5">
                            <span
                              className={`text-[11px] font-mono-numbers px-1.5 py-0.5 rounded-pill ${
                                isLow
                                  ? 'bg-warning-bg text-warning-fg border border-warning-border font-bold'
                                  : 'bg-paper-2 text-muted border border-rule'
                              }`}
                            >
                              {conf}% sure
                            </span>
                            {f.corrected_value && (
                              <span className="text-[11px] bg-success-bg text-success-fg border border-success-border px-1.5 py-0.5 rounded-pill font-medium">
                                Corrected
                              </span>
                            )}
                          </div>
                        </div>

                        <div className="grid grid-cols-2 gap-2 text-xs mt-1.5">
                          <div>
                            <span className="text-muted block text-[11px]">As written</span>
                            <span className="font-mono-numbers font-medium text-ink">
                              {f.raw_text || f.value || '-'}
                            </span>
                          </div>
                          <div>
                            <span className="text-muted block text-[11px]">Understood as</span>
                            <span className="font-mono-numbers font-medium text-ink">
                              {formatFieldValue(f.field_name, f.normalised || f.value)}
                            </span>
                          </div>
                        </div>

                        {f.corrected_value && (
                          <div className="mt-2 pt-1.5 border-t border-rule text-xs text-ink-2">
                            <div>Corrected to: <strong className="font-mono-numbers text-ink">{f.corrected_value}</strong></div>
                            <div className="text-muted">Reason: {f.corrected_reason || 'Verified against document'}</div>
                          </div>
                        )}

                        {isLow && !f.corrected_value && (
                          <div className="mt-2 pt-1.5 border-t border-warning-border flex items-center justify-between">
                            <span className="text-xs text-warning-fg">Not read clearly, please check</span>
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation()
                                handleOpenFix(f)
                              }}
                              className="px-2 py-0.5 rounded-input bg-warning text-paper hover:opacity-90 text-xs font-medium flex items-center gap-1 focus-visible:outline-2 focus-visible:outline-accent"
                            >
                              <Edit3 className="w-3 h-3" aria-hidden="true" />
                              Fix field
                            </button>
                          </div>
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* TAB 2: RULE PROOFS */}
            {activeTab === 'checks' && (
              <div className="space-y-3">
                <div className="text-xs text-muted">
                  Each check compares the deposit with an AICTE rule.
                </div>

                <div className="space-y-2.5">
                  {caseData.checks.map((chk) => (
                    <div key={chk.id} className="p-3 rounded-input border border-rule bg-paper-2 text-xs">
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-semibold text-ink">{label(chk.rule_id)}</span>
                        <span className={`text-[11px] px-1.5 py-0.5 rounded-pill font-medium border ${
                          chk.outcome === 'pass'
                            ? 'bg-success-bg text-success-fg border-success-border'
                            : 'bg-warning-bg text-warning-fg border-warning-border'
                        }`}>
                          {chk.outcome === 'pass' ? 'Passed' : label(chk.outcome)}
                        </span>
                      </div>
                      <p className="text-ink-2 text-xs leading-normal">{chk.message}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB 3: LETTER PROTECTION CLAUSES */}
            {activeTab === 'letter' && (
              <div className="space-y-3">
                <div className="text-xs text-muted">
                  Whether the bank letter contains each protection AICTE needs.
                </div>

                <div className="space-y-2.5">
                  {caseData.letter_results.length === 0 ? (
                    <div className="p-4 rounded-input border border-rule text-center text-xs text-muted">
                      No bank letter checked for this deposit.
                    </div>
                  ) : (
                    caseData.letter_results.map((clause) => (
                      <div key={clause.id} className="p-3 rounded-input border border-rule bg-paper text-xs">
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-semibold text-ink">{label(clause.clause_id)}</span>
                          {clause.state === 'pass' ? (
                            <CheckCircle2 className="w-4 h-4 text-success" aria-hidden="true" />
                          ) : (
                            <XCircle className="w-4 h-4 text-warning" aria-hidden="true" />
                          )}
                        </div>
                        <p className="text-xs text-muted mb-2">{clause.state === 'pass' ? 'Found' : 'Not found'} · page {clause.page || 1}</p>
                        {clause.quoted_text && (
                          <blockquote className="p-2 bg-paper-2 border-l-2 border-ink text-xs text-ink-2 rounded-r-input">
                            "{clause.quoted_text}"
                          </blockquote>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}

            {/* TAB 4: BANK SEAL */}
            {activeTab === 'seal' && (
              <div className="space-y-3">
                {caseData.seal_checks.length > 0 ? (
                  <div className="p-4 rounded-input border border-rule bg-paper-2 text-xs space-y-2">
                    <div className="flex items-center gap-2 text-ink font-semibold">
                      <Key className="w-4 h-4 text-muted" aria-hidden="true" />
                      <span>Bank certificate</span>
                      <StatusPill
                        status={caseData.seal_checks[0].result === 'valid' ? 'active' : 'discrepancy'}
                        label={caseData.seal_checks[0].result === 'valid' ? 'Genuine' : 'Could not verify'}
                      />
                    </div>
                    <p className="text-ink-2">
                      Checked on {formatDate(caseData.seal_checks[0].checked_at)} against the bank&apos;s own records.
                    </p>
                  </div>
                ) : (
                  <div className="p-4 rounded-input border border-rule text-center text-xs text-muted">
                    This deposit has no bank certificate to check. It can be confirmed with the bank by letter.
                  </div>
                )}
              </div>
            )}

            {/* TAB 5: AUDIT LOG */}
            {activeTab === 'audit' && (
              <div className="space-y-2 text-xs">
                <div className="text-xs text-muted mb-2">
                  Everything that has happened to this deposit.
                </div>
                <div className="p-2.5 rounded-input border border-rule bg-paper-2 text-xs space-y-1">
                  <div className="text-ink font-medium">Deposit submitted</div>
                  <div className="text-muted text-[11px]">{formatDate(inst.created_at)}</div>
                </div>
                {caseData.decisions.map((d) => (
                  <div key={d.id} className="p-2.5 rounded-input border border-rule bg-paper-2 text-xs space-y-1">
                    <div className="text-ink font-medium">Decision: {label(d.decision)}</div>
                    <div className="text-muted text-[11px]">{d.reason}</div>
                    <div className="text-muted text-[11px]">{formatDate(d.decided_at)}</div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Maker-Checker Decision Console */}
          <div className="p-3 border-t border-rule bg-paper-2">
            {inst.decision_status !== 'undecided' ? (
              <div className="flex items-center justify-between py-1">
                <span className="text-xs text-muted font-medium">Decision</span>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-pill bg-paper border border-rule text-xs font-semibold text-ink">
                  <CheckCircle2 className="w-3.5 h-3.5 text-accent" />
                  {label(inst.decision_status)}
                </span>
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between text-xs mb-2">
                  <span className="text-muted font-medium">Your decision</span>
                  {hasLowConfidenceFields ? (
                    <span className="text-warning font-medium text-xs">
                      Check the unclear details before accepting
                    </span>
                  ) : (
                    <span className="text-success font-medium text-xs">
                      All details checked
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={actionInProgress}
                    onClick={() => handleDecision('return')}
                    className="flex-1 px-3 py-1.5 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
                  >
                    Send back
                  </button>
                  <button
                    type="button"
                    disabled={hasLowConfidenceFields || actionInProgress}
                    onClick={() => handleDecision('accept')}
                    className={`flex-1 px-3 py-1.5 text-xs font-medium rounded-input transition-colors focus-visible:outline-2 focus-visible:outline-accent ${
                      hasLowConfidenceFields || actionInProgress
                        ? 'bg-paper-3 text-muted cursor-not-allowed'
                        : 'bg-accent text-accent-ink hover:opacity-90 shadow-key-accent'
                    }`}
                  >
                    Accept
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Field Correction Modal */}
      {targetField && (
        <ReasonModal
          isOpen={fixModalOpen}
          onClose={() => setFixModalOpen(false)}
          onConfirm={handleConfirmFix}
          title={`Correct ${label(targetField.field_name).toLowerCase()}`}
          description={`The system read "${targetField.raw_text || targetField.value || ''}". Enter the correct value and why.`}
          actionLabel="Save correction"
        >
          <label className="block">
            <span className="block text-xs font-medium text-ink-2 mb-1">Correct value</span>
            <input
              type="text"
              value={correctedValueInput}
              onChange={(e) => setCorrectedValueInput(e.target.value)}
              className="w-full text-sm rounded-input border border-rule-2 bg-paper px-3 py-2 text-ink outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            />
          </label>
        </ReasonModal>
      )}
    </div>
  )
}
