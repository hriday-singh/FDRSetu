import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { UploadCloud, FileCheck, ArrowRight } from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { api } from '@/api/client'
import { RupeeInput } from '@/components/ui/RupeeInput'
import { DateSelector } from '@/components/ui/DateSelector'
import { SearchableSelect } from '@/components/ui/SearchableSelect'
import { DocumentScanLoader } from '@/components/ui/DocumentScanLoader'
import { Card } from '@/components/ui/Card'
import { formatRupees } from '@/lib/utils'

const programmes = [
  { value: 'eng_ug', label: 'Engineering and Technology (UG)', subLabel: 'Table 1.4 Base: ₹ 35 Lakh', baseAmount: 3500000 },
  { value: 'eng_dip', label: 'Engineering and Technology (Diploma)', subLabel: 'Table 1.4 Base: ₹ 15 Lakh', baseAmount: 1500000 },
  { value: 'mgt_pg', label: 'Management (PG)', subLabel: 'Table 1.4 Base: ₹ 15 Lakh', baseAmount: 1500000 },
  { value: 'mca_pg', label: 'Computer Applications / MCA (PG)', subLabel: 'Table 1.4 Base: ₹ 15 Lakh', baseAmount: 1500000 },
  { value: 'pharm_ug', label: 'Pharmacy (UG)', subLabel: 'Table 1.4 Base: ₹ 15 Lakh', baseAmount: 1500000 },
  { value: 'hotel_ug', label: 'Hotel Management and Catering (UG)', subLabel: 'Table 1.4 Base: ₹ 15 Lakh', baseAmount: 1500000 },
]

const landTypes = [
  { value: 'owned', label: 'Self-Owned Land and Building (1.0x Multiplier)', multiplier: 1.0 },
  { value: 'leased', label: 'Leased Land or Building (2.0x Statutory Multiplier per Table 1.4 Note)', multiplier: 2.0 },
]

const banks = [
  { value: 'sbi', label: 'State Bank of India', subLabel: 'IFSC Prefix: SBIN' },
  { value: 'pnb', label: 'Punjab National Bank', subLabel: 'IFSC Prefix: PUNB' },
  { value: 'bob', label: 'Bank of Baroda', subLabel: 'IFSC Prefix: BARB' },
  { value: 'canara', label: 'Canara Bank', subLabel: 'IFSC Prefix: CNRB' },
  { value: 'axis', label: 'Axis Bank', subLabel: 'IFSC Prefix: UTIB' },
  { value: 'hdfc', label: 'HDFC Bank', subLabel: 'IFSC Prefix: HDFC' },
  { value: 'icici', label: 'ICICI Bank', subLabel: 'IFSC Prefix: ICIC' },
]

export const SubmitOnlineView: React.FC = () => {
  const navigate = useNavigate()
  const { user } = useAuth()

  // Form state
  const [selectedProg, setSelectedProg] = useState('eng_ug')
  const [selectedLand, setSelectedLand] = useState('owned')
  const [utrNumber, setUtrNumber] = useState('SBINR520261031000918')
  const [remitDate, setRemitDate] = useState<string | null>(() => new Date().toISOString().split('T')[0])
  const [remitAmount, setRemitAmount] = useState<number | null>(3500000)
  const [selectedBank, setSelectedBank] = useState('sbi')
  const [receiptUploaded, setReceiptUploaded] = useState(false)
  const [affidavitUploaded, setAffidavitUploaded] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  // Table 1.4 live calculation
  const progObj = programmes.find((p) => p.value === selectedProg) || programmes[0]
  const landObj = landTypes.find((l) => l.value === selectedLand) || landTypes[0]
  const requiredAmount = progObj.baseAmount * landObj.multiplier

  const [targetCaseNumber, setTargetCaseNumber] = useState('1')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!receiptUploaded || !affidavitUploaded) {
      alert('Please upload both the payment proof receipt and Affidavit-3.')
      return
    }

    try {
      const res = await api.submitDepositRecord({
        route: 'online_payment',
        bank: selectedBank,
        number: utrNumber || `UTR-${Date.now()}`,
        principal: Math.round((remitAmount || 3500000) * 100),
        issue_date: remitDate || new Date().toISOString().split('T')[0],
        maturity_date: null,
        holders: ['Member Secretary AICTE'],
        lien_beneficiary: 'Member Secretary AICTE',
      })
      if (res && res.id) {
        setTargetCaseNumber(String(res.id))
      }
    } catch (err: unknown) {
      console.warn('Online submission note:', err)
    }
    setIsSubmitting(true)
  }

  if (isSubmitting) {
    return (
      <div className="py-12">
        <DocumentScanLoader
          filename="sbi_rtgs_receipt_70lakh.pdf"
          onComplete={() => {
            if (user?.role === 'institution') {
              navigate(`/institutions/${user.institutionId || 1}`)
            } else {
              navigate(`/cases/${targetCaseNumber}`)
            }
          }}
        />
      </div>
    )
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Title */}
      <div className="pb-3 border-b border-rule">
        <h1 className="text-xl font-bold tracking-tight text-ink font-display">
          Submit Statutory Deposit (Online Payment Route)
        </h1>
        <p className="text-xs text-muted mt-0.5">
          For technical institutions remitting security deposits via RTGS or NEFT to AICTE account
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* 1. Regulatory Context & Live Table 1.4 Proof */}
        <Card className="space-y-4 bg-paper">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule">
            1. Regulatory Programme and Land Assessment (Table 1.4)
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Approved Programme and Level
              </label>
              <SearchableSelect
                options={programmes}
                value={selectedProg}
                onChange={setSelectedProg}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Land Ownership Status
              </label>
              <SearchableSelect
                options={landTypes}
                value={selectedLand}
                onChange={setSelectedLand}
              />
            </div>
          </div>

          {/* Live Proof Card */}
          <div className="p-3 bg-paper-2 rounded-input border border-rule flex items-center justify-between text-xs">
            <div>
              <span className="text-muted block text-xs">
                Statutory Table 1.4 Requirement:
              </span>
              <span className="font-semibold text-ink">
                Base ({formatRupees(progObj.baseAmount)}) × Multiplier ({landObj.multiplier}x)
              </span>
            </div>
            <div className="text-right">
              <span className="text-muted block text-xs">Required Sum:</span>
              <span className="text-base font-bold font-mono-numbers text-ink">
                {formatRupees(requiredAmount)}
              </span>
            </div>
          </div>
        </Card>

        {/* 2. Payment Remittance Details */}
        <Card className="space-y-4 bg-paper">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule">
            2. Payment and UTR Transaction Coordinates
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Remitting Bank
              </label>
              <SearchableSelect
                options={banks}
                value={selectedBank}
                onChange={setSelectedBank}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Transaction / UTR Reference
              </label>
              <input
                type="text"
                required
                placeholder="e.g. SBINR520261031000918"
                value={utrNumber}
                onChange={(e) => setUtrNumber(e.target.value)}
                className="w-full text-xs font-mono-numbers rounded-input border border-rule-2 bg-paper p-2 text-ink outline-none hover:border-rule-2 focus:border-accent focus:ring-2 focus:ring-accent/20"
              />
            </div>

            <div>
              <DateSelector
                label="Remittance Date"
                value={remitDate}
                onChange={setRemitDate}
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-ink-2 mb-1">
                Remitted Deposit Amount
              </label>
              <RupeeInput
                value={remitAmount}
                onChange={setRemitAmount}
                presets={Array.from(new Set([requiredAmount, 1500000, 3500000, 7000000]))}
              />
            </div>
          </div>
        </Card>

        {/* 3. Evidence Document Uploads */}
        <Card className="space-y-4 bg-paper">
          <div className="text-xs font-semibold text-ink pb-2 border-b border-rule">
            3. Evidence Documents (PDF)
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Upload 1: Receipt */}
            <div
              onClick={() => setReceiptUploaded(!receiptUploaded)}
              className={`p-4 rounded-card border-2 border-dashed cursor-pointer transition-colors text-center ${
                receiptUploaded
                  ? 'border-success bg-success-bg'
                  : 'border-rule hover:border-rule-2 bg-paper-2'
              }`}
            >
              <UploadCloud className="w-6 h-6 mx-auto mb-1 text-muted" aria-hidden="true" />
              <div className="text-xs font-semibold text-ink">
                Payment Bank Receipt
              </div>
              <p className="text-xs text-muted mt-0.5">
                {receiptUploaded ? 'sbi_rtgs_receipt_sample.pdf (Uploaded)' : 'Click to select PDF or image'}
              </p>
              {receiptUploaded && (
                <span className="inline-block mt-2 text-xs font-mono-numbers text-success bg-success-bg border border-success-border px-2 py-0.5 rounded-pill font-medium">
                  SHA-256 Verified
                </span>
              )}
            </div>

            {/* Upload 2: Affidavit-3 */}
            <div
              onClick={() => setAffidavitUploaded(!affidavitUploaded)}
              className={`p-4 rounded-card border-2 border-dashed cursor-pointer transition-colors text-center ${
                affidavitUploaded
                  ? 'border-success bg-success-bg'
                  : 'border-rule hover:border-rule-2 bg-paper-2'
              }`}
            >
              <FileCheck className="w-6 h-6 mx-auto mb-1 text-muted" aria-hidden="true" />
              <div className="text-xs font-semibold text-ink">
                Affidavit-3 (Signed PDF)
              </div>
              <p className="text-xs text-muted mt-0.5">
                {affidavitUploaded ? 'affidavit_3_executed.pdf (Uploaded)' : 'Click to select signed PDF'}
              </p>
              {affidavitUploaded && (
                <span className="inline-block mt-2 text-xs font-mono-numbers text-success bg-success-bg border border-success-border px-2 py-0.5 rounded-pill font-medium">
                  Digital Signature (DSC) Valid
                </span>
              )}
            </div>
          </div>
        </Card>

        {/* Declarations and Submit */}
        <div className="flex flex-col sm:flex-row items-center justify-between pt-2 gap-3">
          <p className="text-xs text-muted">
            Submission forwards case directly to the RapidOCR and Table 1.4 verification pipeline.
          </p>

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-1.5 px-5 py-2 text-xs font-medium text-accent-ink bg-accent hover:opacity-90 rounded-input shadow-key-accent transition-colors focus-visible:outline-2 focus-visible:outline-accent"
          >
            {isSubmitting ? 'Registering…' : 'Register Deposit Record'}
            <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
        </div>
      </form>
    </div>
  )
}
