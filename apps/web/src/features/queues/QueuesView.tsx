import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowRight, AlertTriangle } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument } from '@/api/types'
import { Card } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { TenureIndicator } from '@/components/ui/TenureIndicator'
import { formatPaiseToRupees } from '@/lib/utils'

const QUEUE_LABELS: Record<string, { title: string; desc: string }> = {
  needs_correction: {
    title: 'Needs Extraction Correction',
    desc: 'Low-confidence OCR readings or field extraction discrepancies requiring human review before rule execution.',
  },
  needs_review: {
    title: 'Needs Scrutiny Decision',
    desc: 'Deposit instruments with extracted fields ready for scrutiny officer verification and rule evaluation.',
  },
  awaiting_approval: {
    title: 'Awaiting Approver Sign-off',
    desc: 'Cases with proposed decisions awaiting secondary maker-checker approval.',
  },
  awaiting_bank_reply: {
    title: 'Awaiting Bank Confirmation',
    desc: 'Cases paused pending manual bank confirmation letter or simulator verification.',
  },
  awaiting_clearance: {
    title: 'Awaiting Bureau Clearances',
    desc: 'Release requests pending sign-offs from Regional Office, Vigilance, PGRC, or Grants bureau.',
  },
  awaiting_order: {
    title: 'Awaiting Sanction / NOC Order',
    desc: 'Cleared release cases waiting for formal release order generation.',
  },
  release_approval: {
    title: 'Release Approval Desk',
    desc: 'Release orders awaiting executive sign-off before dispatching instruction to bank.',
  },
}

const QUEUE_ROUTES: Record<string, string> = {
  needs_correction: '/queues/needs-correction',
  needs_review: '/queues/needs-review',
  awaiting_approval: '/queues/awaiting-approval',
  awaiting_bank_reply: '/queues/awaiting-bank',
  awaiting_clearance: '/queues/awaiting-clearance',
  awaiting_order: '/queues/awaiting-order',
  release_approval: '/queues/release-approval',
}

export const QueuesView: React.FC = () => {
  const { queue: rawQueue = 'needs_correction' } = useParams<{ queue: string }>()
  const queueKey = rawQueue.replace(/-/g, '_')

  const [items, setItems] = useState<Instrument[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [total, setTotal] = useState(0)

  useEffect(() => {
    async function loadQueue() {
      setLoading(true)
      setError(null)
      try {
        const res = await api.getQueue(queueKey, { limit: 50, offset: 0 })
        setItems(res.items || [])
        setTotal(res.total || 0)
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to load queue items')
      } finally {
        setLoading(false)
      }
    }
    loadQueue()
  }, [queueKey])

  const meta = QUEUE_LABELS[queueKey] || {
    title: `Queue: ${queueKey}`,
    desc: 'Active operational triage items.',
  }

  return (
    <div className="space-y-6">
      {/* Header & Queue Selector */}
      <div className="pb-4 border-b border-rule space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-ink font-display">
              {meta.title}
            </h1>
            <p className="text-xs text-muted mt-0.5">
              {meta.desc}
            </p>
          </div>
          <span className="text-xs font-mono-numbers font-medium px-2.5 py-1 bg-paper-2 border border-rule rounded-pill text-ink-2 self-start sm:self-auto">
            {total} items in queue
          </span>
        </div>

        {/* Queue Switcher Tabs */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 text-xs">
          {Object.keys(QUEUE_LABELS).map((k) => (
            <Link
              key={k}
              to={QUEUE_ROUTES[k] || `/queues/${k}`}
              className={`px-2.5 py-1 rounded-input text-xs whitespace-nowrap transition-colors focus-visible:outline-2 focus-visible:outline-accent ${
                queueKey === k
                  ? 'bg-accent text-accent-ink font-medium shadow-key-accent'
                  : 'bg-paper border border-rule text-ink-2 hover:bg-paper-2'
              }`}
            >
              {k.replace(/_/g, ' ')}
            </Link>
          ))}
        </div>
      </div>

      {error && (
        <div className="p-3 bg-error-bg border border-error-border rounded-input text-xs text-error font-medium">
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-20 text-center text-xs text-muted">
          Loading queue records from API…
        </div>
      ) : items.length === 0 ? (
        <Card className="p-8 text-center space-y-2 bg-paper">
          <p className="text-xs text-muted font-medium">No items currently pending in this queue.</p>
          <p className="text-xs text-muted">All cases under this filter have been processed or moved to another stage.</p>
        </Card>
      ) : (
        <Card className="p-4 bg-paper">
          {/* Desktop Table */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-rule text-muted font-medium">
                  <th className="pb-2">Case ID</th>
                  <th className="pb-2">Instrument No.</th>
                  <th className="pb-2">Bank and Branch</th>
                  <th className="pb-2 text-right">Principal</th>
                  <th className="pb-2">Tenure Progress</th>
                  <th className="pb-2">Priority and Triggers</th>
                  <th className="pb-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {items.map((item) => (
                  <tr key={item.id} className="hover:bg-paper-2 transition-colors">
                    <td className="py-3 font-mono-numbers font-medium text-ink">
                      <Link to={`/cases/${item.id}`} className="hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded">
                        #{item.id}
                      </Link>
                    </td>
                    <td className="py-3 font-mono-numbers text-ink-2">
                      {item.number}
                    </td>
                    <td className="py-3 text-ink-2">
                      {item.bank} {item.branch ? `(${item.branch})` : ''}
                    </td>
                    <td className="py-3 text-right font-mono-numbers font-semibold text-ink">
                      {formatPaiseToRupees(item.principal)}
                    </td>
                    <td className="py-3">
                      {item.issue_date && item.maturity_date ? (
                        <TenureIndicator
                          issueDate={item.issue_date}
                          maturityDate={item.maturity_date}
                          isCompact={true}
                        />
                      ) : (
                        <span className="text-muted">-</span>
                      )}
                    </td>
                    <td className="py-3">
                      <div className="space-y-1">
                        <div className="flex items-center gap-1.5 flex-wrap">
                          {item.review_priority && (
                            <StatusPill status={item.review_priority} label={item.review_priority} />
                          )}
                          <StatusPill status={item.confirmation_status} />
                        </div>
                        {item.priority_reasons && item.priority_reasons.length > 0 && (
                          <div className="text-xs text-muted flex items-center gap-1">
                            <AlertTriangle className="w-3 h-3 text-warning shrink-0" aria-hidden="true" />
                            <span className="truncate max-w-[200px]" title={String(item.priority_reasons[0].reason ?? '')}>
                              {String(item.priority_reasons[0].reason ?? '')}
                            </span>
                          </div>
                        )}
                      </div>
                    </td>
                    <td className="py-3 text-right">
                      <Link
                        to={`/cases/${item.id}`}
                        className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
                      >
                        <span>Open case</span> <ArrowRight className="w-3 h-3" aria-hidden="true" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile Stacked Card View */}
          <div className="md:hidden divide-y divide-rule">
            {items.map((item) => (
              <div key={item.id} className="py-3 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <Link to={`/cases/${item.id}`} className="font-mono-numbers font-semibold text-ink hover:underline">
                    Case #{item.id} · {item.number}
                  </Link>
                  <span className="font-mono-numbers font-bold text-ink">
                    {formatPaiseToRupees(item.principal)}
                  </span>
                </div>
                <div className="text-xs text-muted">
                  {item.bank} {item.branch ? `(${item.branch})` : ''}
                </div>
                {item.issue_date && item.maturity_date && (
                  <TenureIndicator
                    issueDate={item.issue_date}
                    maturityDate={item.maturity_date}
                    isCompact={true}
                  />
                )}
                <div className="flex items-center justify-between pt-1">
                  <div className="flex items-center gap-1.5 flex-wrap">
                    {item.review_priority && (
                      <StatusPill status={item.review_priority} label={item.review_priority} />
                    )}
                    <StatusPill status={item.confirmation_status} />
                  </div>
                  <Link
                    to={`/cases/${item.id}`}
                    className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink"
                  >
                    <span>Open</span> <ArrowRight className="w-3 h-3" aria-hidden="true" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
