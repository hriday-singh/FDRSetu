import React, { useState, useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AlertCircle } from 'lucide-react'
import { api } from '@/api/client'
import type { Instrument } from '@/api/types'
import { SearchableSelect } from '@/components/ui/SearchableSelect'
import { Card } from '@/components/ui/Card'
import { Field, FileField } from '@/components/ui/FormField'
import { label } from '@/lib/labels'
import { formatPaiseToRupees } from '@/lib/utils'

// The four documents AICTE needs before it can release a deposit.
const DOCUMENTS = [
  { kind: 'request_letter', label: 'Request letter, signed by the head of the trust or society' },
  { kind: 'affidavit_6', label: 'Signed affidavit (Annexure 6)' },
  { kind: 'fdr_advice', label: 'Copy of the FDR or payment receipt' },
  { kind: 'loa_eoa', label: 'Latest AICTE approval letter (LoA / EoA)' },
] as const

type DocKind = (typeof DOCUMENTS)[number]['kind']

const RELEASABLE = new Set(['active', 'expiring', 'matured'])

export const ReleaseNewView: React.FC = () => {
  const navigate = useNavigate()
  const [params] = useSearchParams()

  const [deposits, setDeposits] = useState<Instrument[]>([])
  const [depositId, setDepositId] = useState<string | null>(params.get('deposit'))
  const [files, setFiles] = useState<Partial<Record<DocKind, File>>>({})
  const [pendingMatter, setPendingMatter] = useState(false)
  const [declared, setDeclared] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    api
      .getInstruments({ limit: 100 })
      .then((data) => {
        if (!ignore) setDeposits(data.items.filter((d) => RELEASABLE.has(d.lifecycle_status ?? '')))
      })
      .catch((err: unknown) => {
        if (!ignore) setError(err instanceof Error ? err.message : 'Could not load your deposits.')
      })
    return () => {
      ignore = true
    }
  }, [])

  const options = deposits.map((d) => ({
    value: String(d.id),
    label: `${d.number ?? `Deposit ${d.id}`} · ${d.bank ?? ''}`,
    subLabel: `${formatPaiseToRupees(d.principal)} · ${label(d.lifecycle_status)}`,
  }))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!depositId) {
      setError('Please choose the deposit you want released.')
      return
    }
    if (DOCUMENTS.some((d) => !files[d.kind])) {
      setError('Please attach all four documents.')
      return
    }
    if (!declared) {
      setError('Please confirm the declaration.')
      return
    }

    setSubmitting(true)
    try {
      const release = await api.createReleaseRequest({
        instrument_id: Number(depositId),
        reason: 'Release of security deposit',
        embezzlement_matter: pendingMatter,
        declarations: {
          no_dues_to_aicte: true,
          students_not_affected: true,
          no_pending_complaint: !pendingMatter,
        },
      })
      for (const d of DOCUMENTS) {
        await api.uploadDocument('release_case', release.id, d.kind, files[d.kind] as File)
      }
      navigate(`/deposits/${depositId}`)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not send the request. Please try again.')
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-ink font-display">Release a deposit</h1>
        <p className="text-sm text-muted mt-1">Ask AICTE to release a security deposit back to your institution.</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <Card className="space-y-4">
          <h2 className="text-sm font-semibold text-ink">Which deposit?</h2>
          {deposits.length === 0 ? (
            <p className="text-sm text-muted">You have no accepted deposits that can be released yet.</p>
          ) : (
            <Field label="Deposit">
              <SearchableSelect options={options} value={depositId} onChange={setDepositId} placeholder="Choose a deposit" />
            </Field>
          )}
        </Card>

        <Card className="space-y-4">
          <h2 className="text-sm font-semibold text-ink">Documents</h2>
          {DOCUMENTS.map((d) => (
            <FileField
              key={d.kind}
              label={d.label}
              file={files[d.kind] ?? null}
              onChange={(f) => setFiles((prev) => ({ ...prev, [d.kind]: f ?? undefined }))}
            />
          ))}
        </Card>

        <Card className="space-y-4 text-sm">
          <h2 className="text-sm font-semibold text-ink">Declaration</h2>
          <fieldset>
            <legend className="text-ink-2 mb-2">Is any inquiry or court case pending against the institution?</legend>
            <div className="flex flex-wrap gap-4">
              <label className="flex items-center gap-1.5 cursor-pointer text-ink">
                <input type="radio" name="pending" checked={!pendingMatter} onChange={() => setPendingMatter(false)} />
                No
              </label>
              <label className="flex items-center gap-1.5 cursor-pointer text-ink">
                <input type="radio" name="pending" checked={pendingMatter} onChange={() => setPendingMatter(true)} />
                Yes
              </label>
            </div>
          </fieldset>
          <label className="flex items-start gap-2 cursor-pointer">
            <input type="checkbox" checked={declared} onChange={(e) => setDeclared(e.target.checked)} className="mt-1" />
            <span className="text-ink-2">
              I confirm that no dues are payable to AICTE, every admitted student can complete their programme, and
              no complaint or court case is pending on this deposit.
            </span>
          </label>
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
            disabled={submitting || deposits.length === 0}
            className="px-5 py-2 text-sm font-medium text-accent-ink bg-accent rounded-input shadow-key-accent transition-opacity hover:opacity-90 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-accent"
          >
            {submitting ? 'Sending…' : 'Send release request'}
          </button>
        </div>
      </form>
    </div>
  )
}
