import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { AlertTriangle } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument } from '@/api/types'
import { Card } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { TenureIndicator } from '@/components/ui/TenureIndicator'
import { formatPaiseToRupees } from '@/lib/utils'
import { label } from '@/lib/labels'

// Tabs in the order work flows through. `tab` is the short name, `title`/`desc` head the page.
const QUEUES: Record<string, { tab: string; title: string; desc: string; path: string }> = {
  needs_review: {
    tab: 'Ready for review',
    title: 'Ready for review',
    desc: 'Deposits whose documents have been read and are waiting for your decision.',
    path: '/queues/needs-review',
  },
  needs_correction: {
    tab: 'Needs correction',
    title: 'Needs correction',
    desc: 'Some details could not be read clearly from the documents. Check and correct them.',
    path: '/queues/needs-correction',
  },
  awaiting_approval: {
    tab: 'Waiting for approval',
    title: 'Waiting for approval',
    desc: 'Decisions made by a scrutiny officer that need an approver to sign off.',
    path: '/queues/awaiting-approval',
  },
  awaiting_bank_reply: {
    tab: 'Waiting for bank',
    title: 'Waiting for the bank',
    desc: 'Deposits paused until the bank confirms them.',
    path: '/queues/awaiting-bank-reply',
  },
  awaiting_clearance: {
    tab: 'Release clearances',
    title: 'Releases waiting for clearances',
    desc: 'Release requests that need sign-off from other AICTE units.',
    path: '/queues/awaiting-clearance',
  },
  awaiting_order: {
    tab: 'Release orders',
    title: 'Releases waiting for an order',
    desc: 'Cleared release requests that need a release order.',
    path: '/queues/awaiting-order',
  },
  release_approval: {
    tab: 'Releases to approve',
    title: 'Releases to approve',
    desc: 'Release orders that need final approval before AICTE tells the bank.',
    path: '/queues/release-approval',
  },
}

export const QueuesView: React.FC = () => {
  const { queue: rawQueue = 'needs_review' } = useParams<{ queue: string }>()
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

  const meta = QUEUES[queueKey] ?? QUEUES.needs_review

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
            {total} {total === 1 ? 'deposit' : 'deposits'}
          </span>
        </div>

        {/* Queue Switcher Tabs */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 text-xs">
          {Object.entries(QUEUES).map(([k, q]) => (
            <Link
              key={k}
              to={q.path}
              className={`px-2.5 py-1 rounded-input text-xs whitespace-nowrap transition-colors focus-visible:outline-2 focus-visible:outline-accent ${
                queueKey === k
                  ? 'bg-accent text-accent-ink font-medium shadow-key-accent'
                  : 'bg-paper border border-rule text-ink-2 hover:bg-paper-2'
              }`}
            >
              {q.tab}
            </Link>
          ))}
        </div>
      </div>

      {error && (
        <div className="p-3 bg-error-bg border border-error-border rounded-input text-xs text-error-fg font-medium" role="alert">
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-20 text-center text-xs text-muted">
          Loading…
        </div>
      ) : error ? null : items.length === 0 ? (
        <Card className="p-8 text-center space-y-2 bg-paper">
          <p className="text-sm text-muted font-medium">Nothing waiting here.</p>
        </Card>
      ) : (
        <Card className="p-4 bg-paper">
          {/* Desktop Table */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-rule text-muted font-medium">
                  <th className="pb-2">Deposit</th>
                  <th className="pb-2">Bank</th>
                  <th className="pb-2 text-right">Amount</th>
                  <th className="pb-2">Term</th>
                  <th className="pb-2">Priority</th>
                  <th className="pb-2 text-right"><span className="sr-only">Open</span></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {items.map((item) => (
                  <tr key={item.id} className="hover:bg-paper-2 transition-colors">
                    <td className="py-3 font-mono-numbers font-medium text-ink">
                      <Link to={`/cases/${item.id}`} className="hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded">
                        {item.number || `Deposit ${item.id}`}
                      </Link>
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
                            <StatusPill status={item.review_priority} label={`${label(item.review_priority)} priority`} />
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
                        <span>Open</span>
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
                    {item.number || `Deposit ${item.id}`}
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
                      <StatusPill status={item.review_priority} label={`${label(item.review_priority)} priority`} />
                    )}
                    <StatusPill status={item.confirmation_status} />
                  </div>
                  <Link
                    to={`/cases/${item.id}`}
                    className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink"
                  >
                    <span>Open</span>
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
