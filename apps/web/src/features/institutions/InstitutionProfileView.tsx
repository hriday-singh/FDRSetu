import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '@/api/client'
import type { Institution, Instrument } from '@/api/types'
import { StatusPill } from '@/components/ui/StatusPill'
import { TenureIndicator } from '@/components/ui/TenureIndicator'
import { Card } from '@/components/ui/Card'
import { formatPaiseToRupees } from '@/lib/utils'

export const InstitutionProfileView: React.FC = () => {
  const { id = '1' } = useParams<{ id: string }>()
  const [inst, setInst] = useState<Institution | null>(null)
  const [instruments, setInstruments] = useState<Instrument[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let ignore = false
    async function load() {
      try {
        const numericId = parseInt(id, 10) || 1
        const [instData, instsData] = await Promise.all([
          api.getInstitution(numericId).catch(() => null),
          api.getInstruments({ institution_id: numericId }).catch(() => ({ items: [], total: 0, limit: 50, offset: 0 })),
        ])
        if (!ignore) {
          setInst(instData)
          setInstruments(instsData.items || [])
        }
      } finally {
        if (!ignore) setLoading(false)
      }
    }
    load()
    return () => {
      ignore = true
    }
  }, [id])

  if (loading) {
    return (
      <div className="py-20 text-center text-xs text-muted font-mono">
        Loading institution profile records…
      </div>
    )
  }

  const institutionName = inst?.name || `Institution #${id}`
  const permanentId = inst?.permanent_id || `1-SYNTH-${id.padStart(4, '0')}`
  const totalPrincipalPaise = instruments.reduce((sum, item) => sum + (item.principal || 0), 0)

  return (
    <div className="space-y-6">
      {/* Institution Header */}
      <div className="pb-4 border-b border-rule">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-xl font-bold tracking-tight text-ink font-display">
                {institutionName}
              </h1>
              <span className="px-2 py-0.5 rounded-pill text-xs bg-success-bg border border-success-border text-success-fg font-medium">
                Registered Entity
              </span>
            </div>
            <p className="text-xs text-muted mt-1">
              AICTE Permanent ID: <strong className="font-mono-numbers text-ink">{permanentId}</strong> | Region: {inst?.region_category || 'Central'} | Ownership: {inst?.ownership || 'Private'}
            </p>
          </div>

          <div className="text-right">
            <span className="text-xs text-muted block">Total Statutory Security Held</span>
            <span className="text-xl font-bold font-mono-numbers text-ink">
              {formatPaiseToRupees(totalPrincipalPaise)}
            </span>
          </div>
        </div>
      </div>

      {/* Profile Details Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="bg-paper p-4">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule mb-3">
            Governance and Entity
          </div>
          <div className="space-y-2 text-xs">
            <div>
              <span className="text-muted block text-xs">Trust / Sponsoring Society:</span>
              <span className="font-medium text-ink">{inst?.trust_name || 'Educational Foundation'}</span>
            </div>
            <div>
              <span className="text-muted block text-xs">Campus Address:</span>
              <span className="font-medium text-ink">{inst?.address || 'AICTE Affiliated Campus'}</span>
            </div>
            <div>
              <span className="text-muted block text-xs">Ownership Type:</span>
              <span className="text-ink-2 capitalize">{inst?.ownership || 'Private'}</span>
            </div>
          </div>
        </Card>

        <Card className="bg-paper p-4">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule mb-3">
            Statutory Deposit Summary
          </div>
          <div className="space-y-2 text-xs">
            <div>
              <span className="text-muted block text-xs">Active Registered Instruments:</span>
              <span className="font-medium text-ink">{instruments.length} deposits</span>
            </div>
            <div>
              <span className="text-muted block text-xs">Compliance Status:</span>
              <span className="text-success font-medium">All liens marked to Member Secretary AICTE</span>
            </div>
            <div>
              <span className="text-muted block text-xs">Verification Protocol:</span>
              <span className="text-ink-2 font-mono text-[11px]">SimBank Ed25519 Cryptographic Verification</span>
            </div>
          </div>
        </Card>

        <Card className="bg-paper p-4">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule mb-3">
            Quick Actions
          </div>
          <div className="space-y-2">
            <Link
              to="/submit/legacy"
              className="block w-full text-center px-3 py-2 rounded-input border border-rule bg-paper hover:bg-paper-2 text-xs font-medium text-ink transition-colors"
            >
              Submit Deposit Instrument
            </Link>
            <Link
              to="/release/new"
              className="block w-full text-center px-3 py-2 rounded-input border border-rule bg-paper hover:bg-paper-2 text-xs font-medium text-ink transition-colors"
            >
              Request Maturity Release
            </Link>
          </div>
        </Card>
      </div>

      {/* Instruments Table */}
      <Card className="bg-paper p-0 overflow-hidden">
        <div className="p-4 border-b border-rule flex items-center justify-between">
          <div className="text-xs font-semibold text-ink">
            Registered Deposit Instruments ({instruments.length})
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-rule bg-paper-2 text-muted font-medium">
                <th className="p-3">Instrument Number</th>
                <th className="p-3">Issuing Bank</th>
                <th className="p-3 text-right">Principal</th>
                <th className="p-3">Tenure</th>
                <th className="p-3">Confirmation</th>
                <th className="p-3">Status</th>
                <th className="p-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {instruments.length === 0 ? (
                <tr>
                  <td colSpan={7} className="p-6 text-center text-muted">
                    No security deposit instruments found for this institution.
                  </td>
                </tr>
              ) : (
                instruments.map((item) => (
                  <tr key={item.id} className="hover:bg-paper-2 transition-colors">
                    <td className="p-3 font-mono-numbers font-medium text-ink">
                      <Link to={`/cases/${item.id}`} className="hover:underline">
                        {item.number || `Instrument #${item.id}`}
                      </Link>
                      <div className="text-xs text-muted">Route: {item.route}</div>
                    </td>
                    <td className="p-3 text-ink-2">
                      <div>{item.bank || 'Simulated Bank'}</div>
                      <div className="text-xs text-muted">{item.branch || '-'}</div>
                    </td>
                    <td className="p-3 text-right font-mono-numbers font-bold text-ink">
                      {formatPaiseToRupees(item.principal)}
                    </td>
                    <td className="p-3">
                      <TenureIndicator
                        issueDate={item.issue_date}
                        maturityDate={item.maturity_date}
                        isCompact={true}
                      />
                    </td>
                    <td className="p-3">
                      <StatusPill status={item.confirmation_status} />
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
    </div>
  )
}
