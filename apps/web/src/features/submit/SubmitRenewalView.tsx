import React, { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { AlertCircle } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument } from '@/api/types'
import { RupeeInput } from '@/components/ui/RupeeInput'
import { DateSelector } from '@/components/ui/DateSelector'
import { Card } from '@/components/ui/Card'
import { Field, FileField, inputClass } from '@/components/ui/FormField'
import { formatDate, formatPaiseToRupees } from '@/lib/utils'

const LIEN_HOLDER = 'Member Secretary AICTE'

/** Replace a maturing deposit with a renewed FDR, keeping the link between the two. */
export const SubmitRenewalView: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const [original, setOriginal] = useState<Instrument | null>(null)
  const [number, setNumber] = useState('')
  const [issueDate, setIssueDate] = useState<string | null>(null)
  const [maturityDate, setMaturityDate] = useState<string | null>(null)
  const [amount, setAmount] = useState<number | null>(null)
  const [reason, setReason] = useState('Renewed on maturity')
  const [file, setFile] = useState<File | null>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    api
      .getInstrument(Number(id))
      .then((d) => {
        if (ignore) return
        setOriginal(d)
        setAmount(d.principal / 100)
      })
      .catch((err: unknown) => {
        if (!ignore) setError(err instanceof Error ? err.message : 'Could not load the deposit.')
      })
    return () => {
      ignore = true
    }
  }, [id])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!original) return
    if (!number.trim() || !issueDate || !maturityDate || !amount) {
      setError('Please fill in the new FDR number, dates and amount.')
      return
    }
    if (!file) {
      setError('Please attach a copy of the new FDR.')
      return
    }
    setSaving(true)
    try {
      const paise = Math.round(amount * 100)
      const renewed = await api.submitRenewal(original.id, {
        route: 'legacy_fdr',
        bank: original.bank,
        branch: original.branch,
        ifsc: original.ifsc,
        number: number.trim(),
        holders: original.holders,
        principal: paise,
        issue_date: issueDate,
        maturity_date: maturityDate,
        lien_beneficiary: LIEN_HOLDER,
        lien_amount: paise,
        reason: reason.trim() || 'Renewed on maturity',
      })
      await api.uploadDocument('instrument', renewed.id, 'fdr_advice', file)
      navigate(`/deposits/${renewed.id}`)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not save the renewal. Please try again.')
      setSaving(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-ink font-display">Renew or replace a deposit</h1>
        <p className="text-sm text-muted mt-1">Add the new FDR so your deposit stays in place without a gap.</p>
      </div>

      {original && (
        <Card className="bg-paper-2">
          <h2 className="text-xs font-medium text-muted mb-2">Deposit being renewed</h2>
          <p className="text-sm text-ink">
            <span className="font-medium">{original.number}</span> · {original.bank} · {formatPaiseToRupees(original.principal)}
            {original.maturity_date ? ` · matures ${formatDate(original.maturity_date)}` : ''}
          </p>
        </Card>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        <Card className="space-y-4">
          <h2 className="text-sm font-semibold text-ink">New FDR</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="New FDR number">
              <input type="text" value={number} onChange={(e) => setNumber(e.target.value)} className={inputClass} required />
            </Field>
            <Field label="Amount">
              <RupeeInput value={amount} onChange={setAmount} />
            </Field>
            <div>
              <DateSelector label="Issue date" value={issueDate} onChange={setIssueDate} />
            </div>
            <div>
              <DateSelector label="Maturity date" value={maturityDate} onChange={setMaturityDate} />
            </div>
          </div>
          <Field label="Note (optional)">
            <input type="text" value={reason} onChange={(e) => setReason(e.target.value)} className={inputClass} />
          </Field>
          <FileField label="Copy of the new FDR" file={file} onChange={setFile} />
        </Card>

        {error && (
          <div role="alert" className="flex items-start gap-2 p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving || !original}
            className="px-5 py-2 text-sm font-medium text-accent-ink bg-accent rounded-input shadow-key-accent transition-opacity hover:opacity-90 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-accent"
          >
            {saving ? 'Saving…' : 'Submit renewal'}
          </button>
        </div>
      </form>
    </div>
  )
}
