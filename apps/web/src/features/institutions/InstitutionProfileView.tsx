import React, { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '@/api/client'
import type { Institution, Instrument } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { DepositTable } from '@/features/deposits/DepositTable'
import { depositStatus, label } from '@/lib/labels'
import { formatPaiseToRupees } from '@/lib/utils'

const HELD = new Set(['active', 'expiring', 'matured'])

/** One institution and all its deposits, for AICTE staff. */
export const InstitutionProfileView: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const [institution, setInstitution] = useState<Institution | null>(null)
  const [deposits, setDeposits] = useState<Instrument[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    const institutionId = Number(id)
    Promise.all([api.getInstitution(institutionId), api.getInstruments({ institution_id: institutionId, limit: 100 })])
      .then(([i, d]) => {
        if (ignore) return
        setInstitution(i)
        setDeposits(d.items)
      })
      .catch((err: unknown) => {
        if (!ignore) setError(err instanceof Error ? err.message : 'Could not load this institution.')
      })
    return () => {
      ignore = true
    }
  }, [id])

  if (error) return <p className="text-sm text-error-fg">{error}</p>
  if (!institution) return <p className="py-20 text-center text-sm text-muted">Loading…</p>

  const held = deposits.filter((d) => HELD.has(depositStatus(d))).reduce((sum, d) => sum + d.principal, 0)

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">{institution.name}</h1>
          <p className="text-sm text-muted mt-1">
            {[institution.permanent_id && `AICTE ID ${institution.permanent_id}`, institution.ownership && label(institution.ownership)]
              .filter(Boolean)
              .join(' · ')}
          </p>
        </div>
        <div className="sm:text-right">
          <span className="text-xs text-muted block">Held by AICTE</span>
          <span className="text-xl font-bold font-mono-numbers text-ink">{formatPaiseToRupees(held)}</span>
        </div>
      </div>

      {(institution.trust_name || institution.address) && (
        <Card>
          <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
            {institution.trust_name && (
              <div>
                <dt className="text-xs text-muted">Trust or society</dt>
                <dd className="text-ink mt-0.5">{institution.trust_name}</dd>
              </div>
            )}
            {institution.address && (
              <div>
                <dt className="text-xs text-muted">Address</dt>
                <dd className="text-ink mt-0.5">{institution.address}</dd>
              </div>
            )}
          </dl>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Deposits ({deposits.length})</CardTitle>
        </CardHeader>
        <DepositTable deposits={deposits} linkTo={(depositId) => `/cases/${depositId}`} />
      </Card>
    </div>
  )
}
