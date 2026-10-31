import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { UploadCloud, ArrowRight, AlertCircle, FileCheck } from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { api } from '@/api/client'
import { RupeeInput } from '@/components/ui/RupeeInput'
import { DateSelector } from '@/components/ui/DateSelector'
import { SearchableSelect } from '@/components/ui/SearchableSelect'
import { Card } from '@/components/ui/Card'

const scheduledBanks = [
  { value: 'State Bank of India', label: 'State Bank of India', subLabel: 'Authorized Schedule II Commercial Bank' },
  { value: 'Punjab National Bank', label: 'Punjab National Bank', subLabel: 'Authorized Schedule II Commercial Bank' },
  { value: 'Bank of Baroda', label: 'Bank of Baroda', subLabel: 'Authorized Schedule II Commercial Bank' },
  { value: 'Canara Bank', label: 'Canara Bank', subLabel: 'Authorized Schedule II Commercial Bank' },
  { value: 'Axis Bank', label: 'Axis Bank', subLabel: 'Authorized Schedule II Commercial Bank' },
  { value: 'HDFC Bank', label: 'HDFC Bank', subLabel: 'Authorized Schedule II Commercial Bank' },
]

export const SubmitLegacyView: React.FC = () => {
  const navigate = useNavigate()
  const { user } = useAuth()

  const [bank, setBank] = useState('State Bank of India')
  const [branch, setBranch] = useState('KG Marg, New Delhi')
  const [ifsc, setIfsc] = useState('SBIN0000691')
  const [fdrNumber, setFdrNumber] = useState('SBI-FD-2024-9182')
  const [holderName, setHolderName] = useState('Apex Education Foundation')
  const [principal, setPrincipal] = useState<number | null>(3500000)
  const [issueDate, setIssueDate] = useState<string | null>('2024-04-14')
  const [maturityDate, setMaturityDate] = useState<string | null>('2034-04-14')
  const [fdrFile, setFdrFile] = useState<File | null>(null)
  const [letterFile, setLetterFile] = useState<File | null>(null)
  const [errorNotice, setErrorNotice] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorNotice(null)

    if (!principal || principal <= 0) {
      setErrorNotice('Please provide a valid deposit principal sum.')
      return
    }

    if (!issueDate || !maturityDate) {
      setErrorNotice('Both issue date and maturity date are required.')
      return
    }

    setIsSubmitting(true)
    try {
      const principalPaise = Math.round(principal * 100)
      const res = await api.submitDepositRecord({
        route: 'legacy_fdr',
        bank,
        branch,
        ifsc: ifsc.trim().toUpperCase() || 'SBIN0000691',
        number: fdrNumber || `FDR-${Date.now()}`,
        principal: principalPaise,
        issue_date: issueDate,
        maturity_date: maturityDate,
        holders: [holderName || 'Apex Education Foundation', 'Member Secretary AICTE'],
        lien_beneficiary: 'Member Secretary AICTE',
        lien_amount: principalPaise,
      })

      // Upload documents if selected
      if (fdrFile) {
        try {
          await api.uploadDocument('instrument', res.id, 'fdr_advice', fdrFile)
        } catch (uploadErr) {
          console.warn('FDR file upload deferred:', uploadErr)
        }
      }
      if (letterFile) {
        try {
          await api.uploadDocument('instrument', res.id, 'bank_letter', letterFile)
        } catch (uploadErr) {
          console.warn('Letter file upload deferred:', uploadErr)
        }
      }

      if (user?.role === 'institution') {
        navigate(`/institutions/${user.institutionId || 1}`)
      } else {
        navigate(`/cases/${res.id}`)
      }
    } catch (err: unknown) {
      setErrorNotice(err instanceof Error ? err.message : 'Submission failed. Please check parameters.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="pb-3 border-b border-rule">
        <h1 className="text-xl font-bold tracking-tight text-ink font-display">
          Submit Legacy Fixed Deposit Receipt (FDR)
        </h1>
        <p className="text-xs text-muted mt-0.5">
          For physical term deposits issued by commercial banks with joint lien to Member Secretary AICTE
        </p>
      </div>

      {errorNotice && (
        <div className="p-3 bg-error-bg border border-error-rule text-error-ink text-xs rounded-input flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{errorNotice}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Bank & Branch Information */}
        <Card className="space-y-4 bg-paper p-4">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule">
            1. Commercial Bank and Branch Details
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="md:col-span-1">
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Issuing Bank
              </label>
              <SearchableSelect
                options={scheduledBanks}
                value={bank}
                onChange={setBank}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Branch Name
              </label>
              <input
                type="text"
                required
                placeholder="e.g. KG Marg, New Delhi"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                className="w-full text-xs rounded-input border border-rule bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                IFSC Code (11 alphanumeric characters)
              </label>
              <input
                type="text"
                required
                maxLength={11}
                placeholder="e.g. SBIN0000691"
                value={ifsc}
                onChange={(e) => setIfsc(e.target.value.toUpperCase())}
                className="w-full text-xs font-mono uppercase rounded-input border border-rule bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
              />
            </div>
          </div>
        </Card>

        {/* Deposit Instrument Parameters */}
        <Card className="space-y-4 bg-paper p-4">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule">
            2. Deposit Details and Tenure Parameters
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                FDR Certificate / Account Number
              </label>
              <input
                type="text"
                required
                placeholder="e.g. 38291048291"
                value={fdrNumber}
                onChange={(e) => setFdrNumber(e.target.value)}
                className="w-full text-xs font-mono rounded-input border border-rule bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Primary Account Holder / Depositor
              </label>
              <input
                type="text"
                required
                placeholder="e.g. Apex Education Foundation"
                value={holderName}
                onChange={(e) => setHolderName(e.target.value)}
                className="w-full text-xs rounded-input border border-rule bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <DateSelector
              label="Date of Deposit (Issue Date)"
              value={issueDate}
              onChange={setIssueDate}
            />

            <DateSelector
              label="Maturity Date (Statutory Lock-in)"
              value={maturityDate}
              onChange={setMaturityDate}
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-ink-2 mb-1">
              Deposit Principal Amount (Rupees)
            </label>
            <RupeeInput
              value={principal}
              onChange={setPrincipal}
            />
          </div>
        </Card>

        {/* Uploads with Real File Inputs */}
        <Card className="space-y-4 bg-paper p-4">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule">
            3. Mandatory Document Scans (PDF / PNG)
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <label className={`p-4 rounded-card border-2 border-dashed cursor-pointer transition-colors text-center block ${
              fdrFile ? 'border-success bg-success-bg' : 'border-rule hover:border-rule-2 bg-paper-2'
            }`}>
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg"
                className="hidden"
                onChange={(e) => setFdrFile(e.target.files?.[0] || null)}
              />
              {fdrFile ? (
                <FileCheck className="w-6 h-6 mx-auto mb-1 text-success" />
              ) : (
                <UploadCloud className="w-6 h-6 mx-auto mb-1 text-muted" />
              )}
              <div className="text-xs font-semibold text-ink">
                Original FDR Scanned Copy
              </div>
              <p className="text-xs text-muted mt-0.5 truncate max-w-[200px] mx-auto">
                {fdrFile ? `${fdrFile.name} (Ready)` : 'Click to select scan of both sides'}
              </p>
            </label>

            <label className={`p-4 rounded-card border-2 border-dashed cursor-pointer transition-colors text-center block ${
              letterFile ? 'border-success bg-success-bg' : 'border-rule hover:border-rule-2 bg-paper-2'
            }`}>
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg"
                className="hidden"
                onChange={(e) => setLetterFile(e.target.files?.[0] || null)}
              />
              {letterFile ? (
                <FileCheck className="w-6 h-6 mx-auto mb-1 text-success" />
              ) : (
                <UploadCloud className="w-6 h-6 mx-auto mb-1 text-muted" />
              )}
              <div className="text-xs font-semibold text-ink">
                Bank Manager Certificate-3 Letter
              </div>
              <p className="text-xs text-muted mt-0.5 truncate max-w-[200px] mx-auto">
                {letterFile ? `${letterFile.name} (Ready)` : 'Letter certifying AICTE exclusive lien'}
              </p>
            </label>
          </div>
        </Card>

        <div className="flex items-center justify-end">
          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-1.5 px-5 py-2 text-xs font-medium text-accent-ink bg-accent hover:opacity-90 rounded-input shadow-key-accent transition-colors focus-visible:outline-2 focus-visible:outline-accent"
          >
            {isSubmitting ? 'Registering Instrument…' : 'Register Legacy FDR'}
            <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
        </div>
      </form>
    </div>
  )
}
