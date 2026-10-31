import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Link2, ArrowRight, UploadCloud } from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { api } from '@/api/client'
import { RupeeInput } from '@/components/ui/RupeeInput'
import { DateSelector } from '@/components/ui/DateSelector'
import { Card } from '@/components/ui/Card'
import { TenureIndicator } from '@/components/ui/TenureIndicator'
import { formatRupees } from '@/lib/utils'

export const SubmitRenewalView: React.FC = () => {
  const { id = 'inst-02' } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { user } = useAuth()

  const [newFdrNumber, setNewFdrNumber] = useState('PNB-FD-2026-9901')
  const [newIssueDate, setNewIssueDate] = useState<string | null>('2026-11-12')
  const [newMaturityDate, setNewMaturityDate] = useState<string | null>('2036-11-12')
  const [newPrincipal, setNewPrincipal] = useState<number | null>(1500000)
  const [renewalReason, setRenewalReason] = useState(
    'Extension of 10-year statutory compliance period under AICTE Approval Process Handbook Clause 1.12'
  )
  const [evidenceUploaded, setEvidenceUploaded] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!evidenceUploaded) {
      alert('Please upload the renewal confirmation advice.')
      return
    }

    setIsSubmitting(true)
    try {
      const res = await api.submitDepositRecord({
        route: 'renewal',
        parentInstrumentId: id,
        newFdrNumber,
        newIssueDate,
        newMaturityDate,
        newPrincipal,
        renewalReason,
      })
      if (user?.role === 'institution') {
        navigate(`/institutions/${user.institutionId || 1}`)
      } else {
        navigate(`/cases/${res.id}`)
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="pb-3 border-b border-rule">
        <h1 className="text-xl font-bold tracking-tight text-ink font-display">
          Renew or Replace Statutory Deposit
        </h1>
        <p className="text-xs text-muted mt-0.5">
          Link renewal instrument to preserve continuous statutory deposit coverage without gaps
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Original Instrument Summary (Locked) */}
        <Card className="bg-paper-2 border-rule">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-ink mb-2">
            <Link2 className="w-4 h-4 text-muted" aria-hidden="true" />
            <span>Predecessor Instrument Details (Locked Lineage)</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div>
              <span className="text-muted block text-xs">Original FDR No:</span>
              <span className="font-mono-numbers font-medium text-ink">PNB-FD-2016-9921</span>
            </div>
            <div>
              <span className="text-muted block text-xs">Issuing Bank:</span>
              <span className="text-ink">Punjab National Bank</span>
            </div>
            <div>
              <span className="text-muted block text-xs">Held Principal:</span>
              <span className="font-mono-numbers font-bold text-ink">{formatRupees(1500000)}</span>
            </div>
            <div>
              <span className="text-muted block text-xs mb-1">Tenure and Holding:</span>
              <TenureIndicator issueDate="2016-11-12" maturityDate="2026-11-12" isCompact={true} />
            </div>
          </div>
        </Card>

        {/* New Renewal Details */}
        <Card className="space-y-4 bg-paper">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule">
            New Renewal Coordinates
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                New FDR / Advice Number
              </label>
              <input
                type="text"
                required
                value={newFdrNumber}
                onChange={(e) => setNewFdrNumber(e.target.value)}
                className="w-full text-xs font-mono-numbers rounded-input border border-rule-2 bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Renewal Effective Date
              </label>
              <DateSelector
                value={newIssueDate}
                onChange={setNewIssueDate}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                New Maturity Date
              </label>
              <DateSelector
                value={newMaturityDate}
                onChange={setNewMaturityDate}
                showHandbookPresets={true}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-ink-2 mb-1">
              Renewed Principal Amount
            </label>
            <RupeeInput
              value={newPrincipal}
              onChange={setNewPrincipal}
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-ink-2 mb-1">
              Reason for Renewal or Replacement
            </label>
            <textarea
              rows={2}
              value={renewalReason}
              onChange={(e) => setRenewalReason(e.target.value)}
              className="w-full text-xs rounded-input border border-rule-2 bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
            />
          </div>
        </Card>

        {/* Renewal Advice Upload */}
        <Card className="bg-paper">
          <div
            onClick={() => setEvidenceUploaded(!evidenceUploaded)}
            className={`p-4 rounded-card border-2 border-dashed cursor-pointer transition-colors text-center ${
              evidenceUploaded ? 'border-success bg-success-bg' : 'border-rule hover:border-rule-2 bg-paper-2'
            }`}
          >
            <UploadCloud className="w-6 h-6 mx-auto mb-1 text-muted" aria-hidden="true" />
            <div className="text-xs font-semibold text-ink">
              Bank Renewal Advice / Extended Certificate
            </div>
            <p className="text-xs text-muted mt-0.5">
              {evidenceUploaded ? 'pnb_renewal_advice_signed.pdf (Uploaded)' : 'Click to select signed renewal advice scan'}
            </p>
          </div>
        </Card>

        <div className="flex items-center justify-end">
          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-1.5 px-5 py-2 text-xs font-medium text-accent-ink bg-accent hover:opacity-90 rounded-input shadow-key-accent transition-colors focus-visible:outline-2 focus-visible:outline-accent"
          >
            {isSubmitting ? 'Linking…' : 'Submit Renewal Record'}
            <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
        </div>
      </form>
    </div>
  )
}
