import React from 'react'
import { Link } from 'react-router-dom'
import type { Instrument } from '@/api/types'
import { StatusPill } from '@/components/ui/StatusPill'
import { depositStatus } from '@/lib/labels'
import { formatDate, formatPaiseToRupees, relativeDays } from '@/lib/utils'

/** Deposits as a table on desktop and a list on phones. `linkTo` picks the page each row opens. */
export const DepositTable: React.FC<{ deposits: Instrument[]; linkTo: (id: number) => string }> = ({ deposits, linkTo }) => {
  if (deposits.length === 0) {
    return <p className="text-sm text-muted">No deposits yet.</p>
  }
  return (
    <>
      {/* Desktop */}
      <table className="hidden md:table w-full text-left text-sm">
        <thead>
          <tr className="border-b border-rule text-xs text-muted">
            <th className="pb-2 font-medium">Deposit</th>
            <th className="pb-2 font-medium">Bank</th>
            <th className="pb-2 font-medium text-right">Amount</th>
            <th className="pb-2 font-medium">Matures</th>
            <th className="pb-2 font-medium">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-rule">
          {deposits.map((d) => (
            <tr key={d.id} className="hover:bg-paper-2 transition-colors">
              <td className="py-2.5">
                <Link to={linkTo(d.id)} className="font-medium text-ink hover:underline">
                  {d.number || `Deposit ${d.id}`}
                </Link>
              </td>
              <td className="py-2.5 text-ink-2">{d.bank}</td>
              <td className="py-2.5 text-right font-mono-numbers text-ink">{formatPaiseToRupees(d.principal)}</td>
              <td className="py-2.5 text-ink-2">
                {d.maturity_date ? (
                  <>
                    {formatDate(d.maturity_date)}
                    <span className="block text-xs text-muted">{relativeDays(d.maturity_date)}</span>
                  </>
                ) : (
                  <span className="text-muted">No maturity date</span>
                )}
              </td>
              <td className="py-2.5">
                <StatusPill status={depositStatus(d)} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {/* Mobile */}
      <ul className="md:hidden divide-y divide-rule">
        {deposits.map((d) => (
          <li key={d.id}>
            <Link to={linkTo(d.id)} className="block py-3 space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="font-medium text-sm text-ink">{d.number || `Deposit ${d.id}`}</span>
                <StatusPill status={depositStatus(d)} />
              </div>
              <div className="text-xs text-muted">
                {d.bank} · {formatPaiseToRupees(d.principal)}
                {d.maturity_date ? ` · matures ${formatDate(d.maturity_date)}` : ''}
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
