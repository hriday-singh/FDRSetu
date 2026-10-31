import React, { useState, useEffect, useMemo } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Search, Download } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument } from '@/api/types'
import { StatusPill } from '@/components/ui/StatusPill'
import { TenureIndicator } from '@/components/ui/TenureIndicator'
import { Card } from '@/components/ui/Card'
import { formatPaiseToRupees } from '@/lib/utils'

export const InstrumentsView: React.FC = () => {
  const [searchParams] = useSearchParams()
  const initialSearch = searchParams.get('search') || ''

  const [instruments, setInstruments] = useState<Instrument[]>([])
  const [search, setSearch] = useState(initialSearch)
  const [selectedStatus, setSelectedStatus] = useState<string>('all')
  const [selectedRoute, setSelectedRoute] = useState<string>('all')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function load() {
      try {
        const data = await api.getInstruments()
        setInstruments(data.items || [])
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  const filteredInstruments = useMemo(() => {
    return instruments.filter((inst) => {
      const num = inst.number || ''
      const bank = inst.bank || ''
      const instId = String(inst.institution_id)

      const matchesSearch =
        !search.trim() ||
        num.toLowerCase().includes(search.toLowerCase()) ||
        bank.toLowerCase().includes(search.toLowerCase()) ||
        instId.includes(search)

      const matchesStatus =
        selectedStatus === 'all' || inst.lifecycle_status === selectedStatus

      const matchesRoute =
        selectedRoute === 'all' || inst.route === selectedRoute

      return matchesSearch && matchesStatus && matchesRoute
    })
  }, [instruments, search, selectedStatus, selectedRoute])

  return (
    <div className="space-y-5">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-3 border-b border-rule gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">
            Master Instrument Directory
          </h1>
          <p className="text-xs text-muted mt-0.5">
            Definitive central register of every security deposit and guarantee instrument
          </p>
        </div>

        <button
          type="button"
          onClick={() => alert('Exporting Master Register in CSV format...')}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 active:bg-paper-3 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
        >
          <Download className="w-3.5 h-3.5 text-muted" aria-hidden="true" />
          Export register (CSV)
        </button>
      </div>

      {/* Filter and Search Bar */}
      <Card className="p-3 bg-paper">
        <div className="flex flex-col sm:flex-row gap-2.5">
          {/* Search box */}
          <div className="flex-1 flex items-center border border-rule-2 rounded-input px-3 py-2 bg-paper focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20 transition-colors">
            <Search className="w-4 h-4 text-muted mr-2 shrink-0" aria-hidden="true" />
            <input
              type="text"
              placeholder="Search by FDR No, Institution Name, Permanent ID, or Bank…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              aria-label="Search master directory"
              className="w-full text-xs outline-none bg-transparent placeholder:text-muted text-ink"
            />
          </div>

          {/* Status filter */}
          <div className="flex items-center gap-1.5 shrink-0 flex-wrap">
            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              aria-label="Filter by lifecycle state"
              className="text-xs rounded-input border border-rule-2 bg-paper px-3 py-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
            >
              <option value="all">All Lifecycle States</option>
              <option value="active">Active</option>
              <option value="expiring">Expiring Soon</option>
              <option value="matured">Matured</option>
              <option value="renewed">Renewed</option>
              <option value="released">Released</option>
            </select>

            {/* Route filter */}
            <select
              value={selectedRoute}
              onChange={(e) => setSelectedRoute(e.target.value)}
              aria-label="Filter by route"
              className="text-xs rounded-input border border-rule-2 bg-paper px-3 py-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
            >
              <option value="all">All Routes</option>
              <option value="online">Online Payment</option>
              <option value="legacy">Legacy FDR</option>
              <option value="renewal">Renewal</option>
            </select>

            <button
              type="button"
              onClick={() => api.downloadReport('instruments', 'csv')}
              className="text-xs px-3 py-2 rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink flex items-center gap-1.5 transition-colors focus-visible:outline-2 focus-visible:outline-accent"
              title="Download certified instrument register CSV"
            >
              <Download className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Export CSV</span>
            </button>
          </div>
        </div>
      </Card>

      {/* Table Card */}
      <Card className="p-0 overflow-hidden bg-paper">
        {/* Desktop View */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-rule bg-paper-2 text-muted font-medium">
                <th className="p-3">Instrument Number</th>
                <th className="p-3">Institution and ID</th>
                <th className="p-3">Issuing Bank and Branch</th>
                <th className="p-3 text-right">Principal</th>
                <th className="p-3">Tenure and Holding Progress</th>
                <th className="p-3">Bank Confirmation</th>
                <th className="p-3">Status</th>
                <th className="p-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {loading ? (
                <tr>
                  <td colSpan={8} className="p-6 text-center text-muted text-xs">
                    Loading registry items…
                  </td>
                </tr>
              ) : filteredInstruments.length === 0 ? (
                <tr>
                  <td colSpan={8} className="p-6 text-center text-muted text-xs">
                    No instruments match the current search filters.
                  </td>
                </tr>
              ) : (
                filteredInstruments.map((inst) => (
                  <tr key={inst.id} className="hover:bg-paper-2 transition-colors">
                    <td className="p-3 font-mono-numbers font-medium text-ink">
                      <Link to={`/cases/${inst.id}`} className="hover:underline focus-visible:outline-2 focus-visible:outline-accent rounded">
                        {inst.number || `Instrument #${inst.id}`}
                      </Link>
                      <div className="text-xs text-muted">
                        {inst.route} · {inst.type || 'FDR'}
                      </div>
                    </td>
                    <td className="p-3">
                      <div className="font-medium text-ink">Institution #{inst.institution_id}</div>
                      <div className="text-xs text-muted">Route: {inst.route}</div>
                    </td>
                    <td className="p-3 text-ink-2">
                      <div>{inst.bank || '-'}</div>
                      <div className="text-xs text-muted">{inst.branch || inst.ifsc || '-'}</div>
                    </td>
                    <td className="p-3 text-right font-mono-numbers font-bold text-ink">
                      {formatPaiseToRupees(inst.principal)}
                    </td>
                    <td className="p-3">
                      <TenureIndicator
                        issueDate={inst.issue_date}
                        maturityDate={inst.maturity_date}
                        isCompact={true}
                      />
                    </td>
                    <td className="p-3">
                      <StatusPill status={inst.confirmation_status} />
                    </td>
                    <td className="p-3">
                      <StatusPill status={inst.lifecycle_status || 'active'} />
                    </td>
                    <td className="p-3 text-right">
                      <Link
                        to={`/cases/${inst.id}`}
                        className="px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink transition-colors focus-visible:outline-2 focus-visible:outline-accent"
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

        {/* Mobile Stacked Card View */}
        <div className="md:hidden divide-y divide-rule p-3">
          {loading ? (
            <div className="p-6 text-center text-muted text-xs">
              Loading registry items…
            </div>
          ) : filteredInstruments.length === 0 ? (
            <div className="p-6 text-center text-muted text-xs">
              No instruments match the current search filters.
            </div>
          ) : (
            filteredInstruments.map((inst) => (
              <div key={inst.id} className="py-3 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <Link to={`/cases/${inst.id}`} className="font-mono-numbers font-semibold text-ink hover:underline">
                    {inst.number || `Instrument #${inst.id}`}
                  </Link>
                  <span className="font-mono-numbers font-bold text-ink">
                    {formatPaiseToRupees(inst.principal)}
                  </span>
                </div>
                <div className="text-xs text-ink-2 font-medium">
                  Institution #{inst.institution_id}
                </div>
                <div className="text-xs text-muted">
                  {inst.bank || '-'} · {inst.branch || inst.ifsc || '-'}
                </div>
                <TenureIndicator
                  issueDate={inst.issue_date}
                  maturityDate={inst.maturity_date}
                  isCompact={true}
                />
                <div className="flex items-center justify-between pt-1">
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <StatusPill status={inst.confirmation_status} />
                    <StatusPill status={inst.lifecycle_status || 'active'} />
                  </div>
                  <Link
                    to={`/cases/${inst.id}`}
                    className="px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 text-ink"
                  >
                    Inspect
                  </Link>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  )
}
