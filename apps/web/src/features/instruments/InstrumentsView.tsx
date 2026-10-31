import React, { useState, useEffect, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search, Download } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument } from '@/api/types'
import { Card } from '@/components/ui/Card'
import { SearchableSelect } from '@/components/ui/SearchableSelect'
import { DepositTable } from '@/features/deposits/DepositTable'
import { depositStatus, label } from '@/lib/labels'

// "mismatch" filters on the bank check rather than the deposit status.
const STATUS_FILTERS = ['all', 'undecided', 'active', 'expiring', 'matured', 'release_requested', 'released', 'renewed', 'rejected', 'mismatch']
const ROUTE_FILTERS = ['all', 'legacy_fdr', 'online_payment']

const statusOptions = STATUS_FILTERS.map((v) => ({
  value: v,
  label: v === 'all' ? 'All statuses' : v === 'mismatch' ? 'Bank mismatch' : label(v),
}))
const routeOptions = ROUTE_FILTERS.map((v) => ({ value: v, label: v === 'all' ? 'Any type' : label(v) }))

export const InstrumentsView: React.FC = () => {
  // Search text lives in the address so the header search box can fill it.
  const [params, setParams] = useSearchParams()
  const search = params.get('search') ?? ''
  const [deposits, setDeposits] = useState<Instrument[]>([])
  const [status, setStatus] = useState(params.get('status') ?? 'all')
  const [route, setRoute] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    api
      .getInstruments({ limit: 100 })
      .then((data) => {
        if (!ignore) setDeposits(data.items)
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

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return deposits.filter((d) => {
      const matchesSearch = !q || (d.number ?? '').toLowerCase().includes(q) || (d.bank ?? '').toLowerCase().includes(q)
      const matchesStatus =
        status === 'all' ||
        (status === 'mismatch' ? d.confirmation_status === 'discrepancy' : depositStatus(d) === status)
      const matchesRoute = route === 'all' || d.route === route
      return matchesSearch && matchesStatus && matchesRoute
    })
  }, [deposits, search, status, route])

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">All deposits</h1>
          <p className="text-sm text-muted mt-1">Every security deposit submitted to AICTE.</p>
        </div>
        <button
          type="button"
          onClick={() => api.downloadReport('instruments', 'csv')}
          className="inline-flex items-center gap-1.5 self-start px-3 py-1.5 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
        >
          <Download className="w-3.5 h-3.5" aria-hidden="true" />
          Download list
        </button>
      </div>

      <Card className="p-3">
        <div className="flex flex-col md:flex-row gap-2.5">
          <div className="flex-1 flex items-center border border-rule-2 rounded-input px-3 py-2 bg-paper focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20 transition-colors">
            <Search className="w-4 h-4 text-muted mr-2 shrink-0" aria-hidden="true" />
            <input
              type="text"
              placeholder="Search by deposit number or bank"
              value={search}
              onChange={(e) => setParams(e.target.value ? { search: e.target.value } : {}, { replace: true })}
              aria-label="Search deposits"
              className="w-full text-sm outline-none bg-transparent placeholder:text-muted text-ink"
            />
          </div>
          <SearchableSelect options={statusOptions} value={status} onChange={setStatus} className="md:w-52" />
          <SearchableSelect options={routeOptions} value={route} onChange={setRoute} className="md:w-44" />
        </div>
      </Card>

      {error && (
        <div role="alert" className="p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
          {error}
        </div>
      )}

      <Card>
        {loading ? (
          <p className="text-sm text-muted">Loading…</p>
        ) : (
          <>
            <p className="text-xs text-muted mb-3">
              {filtered.length} of {deposits.length} deposits
            </p>
            <DepositTable deposits={filtered} linkTo={(id) => `/cases/${id}`} />
          </>
        )}
      </Card>
    </div>
  )
}
