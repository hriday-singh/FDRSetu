import React, { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AlertCircle, Landmark, Wallet } from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { api } from '@/api/client'
import { RupeeInput } from '@/components/ui/RupeeInput'
import { DateSelector } from '@/components/ui/DateSelector'
import { SearchableSelect } from '@/components/ui/SearchableSelect'
import { Card } from '@/components/ui/Card'
import { Field, FileField, inputClass } from '@/components/ui/FormField'
import { cn } from '@/lib/utils'

type DepositType = 'existing' | 'online'

const BANKS = [
  'State Bank of India',
  'Punjab National Bank',
  'Bank of Baroda',
  'Canara Bank',
  'Union Bank of India',
  'Bank of India',
  'Indian Bank',
  'Axis Bank',
  'HDFC Bank',
  'ICICI Bank',
].map((b) => ({ value: b, label: b }))

const LIEN_HOLDER = 'Member Secretary AICTE'

export const AddDepositView: React.FC = () => {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const type: DepositType | null =
    params.get('type') === 'online' ? 'online' : params.get('type') === 'existing' ? 'existing' : null

  const [bank, setBank] = useState<string | null>(null)
  const [branch, setBranch] = useState('')
  const [ifsc, setIfsc] = useState('')
  const [reference, setReference] = useState('')
  const [amount, setAmount] = useState<number | null>(null)
  const [issueDate, setIssueDate] = useState<string | null>(null)
  const [maturityDate, setMaturityDate] = useState<string | null>(null)
  const [mainFile, setMainFile] = useState<File | null>(null)
  const [extraFile, setExtraFile] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const isExisting = type === 'existing'

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!bank || !reference.trim() || !amount || !issueDate) {
      setError('Please fill in the bank, reference number, amount and date.')
      return
    }
    if (isExisting && !maturityDate) {
      setError('Please add the maturity date shown on the FDR.')
      return
    }
    if (!mainFile || (!isExisting && !extraFile)) {
      setError(isExisting ? 'Please attach a copy of the FDR.' : 'Please attach the payment receipt and the affidavit.')
      return
    }

    setSaving(true)
    try {
      const paise = Math.round(amount * 100)
      const holder = user?.institutionName
      const record = await api.submitDepositRecord({
        route: isExisting ? 'legacy_fdr' : 'online_payment',
        bank,
        branch: isExisting ? branch.trim() || null : null,
        ifsc: isExisting ? ifsc.trim().toUpperCase() || null : null,
        number: reference.trim(),
        principal: paise,
        issue_date: issueDate,
        maturity_date: isExisting ? maturityDate : null,
        holders: holder ? [holder, LIEN_HOLDER] : [LIEN_HOLDER],
        lien_beneficiary: LIEN_HOLDER,
        lien_amount: isExisting ? paise : null,
      })
      await api.uploadDocument('instrument', record.id, isExisting ? 'fdr_advice' : 'payment_receipt', mainFile)
      if (extraFile) {
        await api.uploadDocument('instrument', record.id, isExisting ? 'bank_letter' : 'affidavit_3', extraFile)
      }
      navigate(`/deposits/${record.id}`)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not save the deposit. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-ink font-display">Add a deposit</h1>
        <p className="text-sm text-muted mt-1">Tell AICTE about a security deposit you have made.</p>
      </div>

      <fieldset className="space-y-2">
        <legend className="text-sm font-medium text-ink mb-2">Do you already have an FDR from the bank?</legend>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <ChoiceCard
            selected={type === 'existing'}
            onSelect={() => setParams({ type: 'existing' })}
            icon={Landmark}
            title="Yes, I have an FDR"
            text="A fixed deposit receipt with a lien to AICTE."
          />
          <ChoiceCard
            selected={type === 'online'}
            onSelect={() => setParams({ type: 'online' })}
            icon={Wallet}
            title="No, I paid online"
            text="Paid by RTGS or NEFT into the AICTE account."
          />
        </div>
      </fieldset>

      {type && (
        <form onSubmit={handleSubmit} className="space-y-6">
          <Card className="space-y-4">
            <h2 className="text-sm font-semibold text-ink">{isExisting ? 'FDR details' : 'Payment details'}</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Field label="Bank">
                <SearchableSelect options={BANKS} value={bank} onChange={setBank} placeholder="Choose bank" />
              </Field>
              <Field label={isExisting ? 'FDR number' : 'Transaction reference (UTR)'}>
                <input
                  type="text"
                  value={reference}
                  onChange={(e) => setReference(e.target.value)}
                  className={inputClass}
                  required
                />
              </Field>
              {isExisting && (
                <>
                  <Field label="Branch (optional)">
                    <input type="text" value={branch} onChange={(e) => setBranch(e.target.value)} className={inputClass} />
                  </Field>
                  <Field label="IFSC (optional)">
                    <input
                      type="text"
                      value={ifsc}
                      onChange={(e) => setIfsc(e.target.value)}
                      maxLength={11}
                      className={cn(inputClass, 'uppercase')}
                    />
                  </Field>
                </>
              )}
              <Field label="Amount">
                <RupeeInput value={amount} onChange={setAmount} />
              </Field>
              <div>
                <DateSelector label={isExisting ? 'Issue date' : 'Date paid'} value={issueDate} onChange={setIssueDate} />
              </div>
              {isExisting && (
                <div>
                  <DateSelector label="Maturity date" value={maturityDate} onChange={setMaturityDate} />
                </div>
              )}
            </div>
          </Card>

          <Card className="space-y-4">
            <h2 className="text-sm font-semibold text-ink">Documents</h2>
            <FileField
              label={isExisting ? 'Copy of the FDR' : 'Payment receipt'}
              file={mainFile}
              onChange={setMainFile}
            />
            <FileField
              label={isExisting ? 'Bank letter confirming the lien (optional)' : 'Signed affidavit (Annexure 3)'}
              file={extraFile}
              onChange={setExtraFile}
            />
          </Card>

          {error && (
            <div role="alert" className="flex items-start gap-2 p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
              <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-3">
            <p className="text-xs text-muted">AICTE will check your documents and let you know if anything is missing.</p>
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2 text-sm font-medium text-accent-ink bg-accent rounded-input shadow-key-accent transition-opacity hover:opacity-90 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-accent"
            >
              {saving ? 'Submitting…' : 'Submit deposit'}
            </button>
          </div>
        </form>
      )}
    </div>
  )
}

const ChoiceCard: React.FC<{
  selected: boolean
  onSelect: () => void
  icon: React.ElementType
  title: string
  text: string
}> = ({ selected, onSelect, icon: Icon, title, text }) => (
  <button
    type="button"
    onClick={onSelect}
    aria-pressed={selected}
    className={cn(
      'flex items-start gap-3 p-4 text-left rounded-card border transition-colors focus-visible:outline-2 focus-visible:outline-accent',
      selected ? 'border-accent bg-paper-2' : 'border-rule bg-paper hover:bg-paper-2'
    )}
  >
    <Icon className="w-5 h-5 mt-0.5 text-ink-2 shrink-0" aria-hidden="true" />
    <span>
      <span className="block text-sm font-semibold text-ink">{title}</span>
      <span className="block text-xs text-muted mt-0.5">{text}</span>
    </span>
  </button>
)
