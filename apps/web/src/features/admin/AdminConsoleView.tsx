import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '@/api/client'
import type { TrustedKey, BankContact, AppSettings } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { StatusPill } from '@/components/ui/StatusPill'
import { cn, formatDate } from '@/lib/utils'

type Section = 'reminders' | 'contacts' | 'keys'

const SECTIONS: { key: Section; label: string }[] = [
  { key: 'reminders', label: 'Reminders' },
  { key: 'contacts', label: 'Bank contacts' },
  { key: 'keys', label: 'Bank signing keys' },
]

function joinDays(days: number[]): string {
  if (days.length <= 1) return days.join('')
  return `${days.slice(0, -1).join(', ')} and ${days[days.length - 1]}`
}

export const AdminConsoleView: React.FC = () => {
  const [section, setSection] = useState<Section>('reminders')
  const [keys, setKeys] = useState<TrustedKey[]>([])
  const [contacts, setContacts] = useState<BankContact[]>([])
  const [settings, setSettings] = useState<AppSettings | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    Promise.all([api.getTrustedKeys(), api.getBankContacts(), api.getSettings()])
      .then(([k, c, s]) => {
        if (ignore) return
        setKeys(k)
        setContacts(c)
        setSettings(s)
      })
      .catch((err: unknown) => {
        if (!ignore) setError(err instanceof Error ? err.message : 'Could not load settings.')
      })
      .finally(() => {
        if (!ignore) setLoading(false)
      })
    return () => {
      ignore = true
    }
  }, [])

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-ink font-display">Settings</h1>
          <p className="text-sm text-muted mt-1">Reminder timings, bank contacts and the keys used to check bank documents.</p>
        </div>
        <Link to="/test-lab" className="self-start text-xs text-muted hover:text-ink hover:underline">
          Open test lab
        </Link>
      </div>

      <div role="tablist" className="flex items-center gap-4 border-b border-rule text-sm overflow-x-auto">
        {SECTIONS.map((s) => (
          <button
            key={s.key}
            type="button"
            role="tab"
            aria-selected={section === s.key}
            onClick={() => setSection(s.key)}
            className={cn(
              'pb-2.5 border-b-2 whitespace-nowrap transition-colors focus-visible:outline-2 focus-visible:outline-accent',
              section === s.key ? 'border-accent font-semibold text-ink' : 'border-transparent text-muted hover:text-ink'
            )}
          >
            {s.label}
          </button>
        ))}
      </div>

      {error && (
        <div role="alert" className="p-3 rounded-input border border-error-border bg-error-bg text-sm text-error-fg">
          {error}
        </div>
      )}

      {loading ? (
        <p className="py-12 text-center text-sm text-muted">Loading…</p>
      ) : (
        <>
          {section === 'reminders' && settings && (
            <Card className="max-w-xl">
              <CardHeader>
                <CardTitle>Reminder timings</CardTitle>
              </CardHeader>
              <dl className="space-y-3 text-sm">
                <Setting term="Remind before maturity" value={`${joinDays(settings.alert_windows_days ?? [])} days before`} />
                <Setting term="Show as maturing soon" value={`${settings.expiring_within_days} days before maturity`} />
                <Setting term="Expect renewal or release" value={`${settings.renewal_window_days} days before maturity`} />
                <Setting term="Flag as not claimed" value={`${settings.unclaimed_after_days} days after maturity`} />
                <Setting term="Check deposits with the bank every day" value={settings.bank_status_sweep ? 'On' : 'Off'} />
              </dl>
            </Card>
          )}

          {section === 'contacts' && (
            <Card>
              <CardHeader>
                <CardTitle>Bank contacts</CardTitle>
                <span className="text-xs text-muted">Where confirmation requests are sent</span>
              </CardHeader>
              {contacts.length === 0 ? (
                <p className="text-sm text-muted">No bank contacts yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-rule text-xs text-muted">
                        <th className="pb-2 font-medium">Bank</th>
                        <th className="pb-2 font-medium">Email</th>
                        <th className="pb-2 font-medium">Contact person</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-rule">
                      {contacts.map((c) => (
                        <tr key={c.id}>
                          <td className="py-2.5 font-medium text-ink">{c.bank}</td>
                          <td className="py-2.5 text-ink-2">{c.email || '-'}</td>
                          <td className="py-2.5 text-ink-2">{c.officer || '-'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          )}

          {section === 'keys' && (
            <Card>
              <CardHeader>
                <CardTitle>Bank signing keys</CardTitle>
                <span className="text-xs text-muted">Used to check that bank certificates and replies are genuine</span>
              </CardHeader>
              {keys.length === 0 ? (
                <p className="text-sm text-muted">No keys yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-rule text-xs text-muted">
                        <th className="pb-2 font-medium">Bank</th>
                        <th className="pb-2 font-medium">Key name</th>
                        <th className="pb-2 font-medium">Added</th>
                        <th className="pb-2 font-medium">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-rule">
                      {keys.map((k) => (
                        <tr key={k.id}>
                          <td className="py-2.5 font-medium text-ink">{k.bank_id}</td>
                          <td className="py-2.5 text-ink-2">{k.key_id}</td>
                          <td className="py-2.5 text-ink-2">{formatDate(k.added_at)}</td>
                          <td className="py-2.5">
                            <StatusPill status={k.revoked_at ? 'blocked' : 'active'} label={k.revoked_at ? 'Revoked' : 'In use'} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          )}
        </>
      )}
    </div>
  )
}

const Setting: React.FC<{ term: string; value: string }> = ({ term, value }) => (
  <div className="flex flex-col sm:flex-row sm:justify-between gap-0.5 sm:gap-4">
    <dt className="text-muted">{term}</dt>
    <dd className="font-medium text-ink">{value}</dd>
  </div>
)
