import React, { useState, useEffect } from 'react'
import { Key, Mail, Sliders, ShieldCheck } from 'lucide-react'
import { api } from '@/api/client'
import type { TrustedKey, BankContact, AppSettings } from '@/api/types'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { formatDate } from '@/lib/utils'

export const AdminConsoleView: React.FC = () => {
  const [activeSection, setActiveSection] = useState<'keys' | 'contacts' | 'settings'>('keys')
  const [keys, setKeys] = useState<TrustedKey[]>([])
  const [contacts, setContacts] = useState<BankContact[]>([])
  const [settings, setSettings] = useState<AppSettings | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let ignore = false
    async function load() {
      try {
        const [keysData, contactsData, settingsData] = await Promise.all([
          api.getTrustedKeys(),
          api.getBankContacts(),
          api.getSettings(),
        ])
        if (!ignore) {
          setKeys(keysData)
          setContacts(contactsData)
          setSettings(settingsData)
        }
      } catch (err: unknown) {
        console.error('Failed to load admin console data:', err)
      } finally {
        if (!ignore) setLoading(false)
      }
    }
    load()
    return () => {
      ignore = true
    }
  }, [])

  return (
    <div className="space-y-6">
      <div className="pb-3 border-b border-rule">
        <h1 className="text-xl font-bold tracking-tight text-ink font-display">
          Bureau administration and key directory
        </h1>
        <p className="text-xs text-muted mt-0.5">
          Manage Ed25519 trusted participant bank keys, official contacts, and statutory surveillance parameters
        </p>
      </div>

      {/* Admin Tab Switcher */}
      <div className="flex items-center gap-4 border-b border-rule text-xs font-medium">
        <button
          type="button"
          onClick={() => setActiveSection('keys')}
          className={`pb-2.5 transition-colors border-b-2 focus-visible:outline-2 focus-visible:outline-accent cursor-pointer ${
            activeSection === 'keys' ? 'border-accent font-semibold text-ink' : 'border-transparent text-muted hover:text-ink'
          }`}
        >
          Trusted Participant Keys ({keys.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveSection('contacts')}
          className={`pb-2.5 transition-colors border-b-2 focus-visible:outline-2 focus-visible:outline-accent cursor-pointer ${
            activeSection === 'contacts' ? 'border-accent font-semibold text-ink' : 'border-transparent text-muted hover:text-ink'
          }`}
        >
          Bank Verification Directory ({contacts.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveSection('settings')}
          className={`pb-2.5 transition-colors border-b-2 focus-visible:outline-2 focus-visible:outline-accent cursor-pointer ${
            activeSection === 'settings' ? 'border-accent font-semibold text-ink' : 'border-transparent text-muted hover:text-ink'
          }`}
        >
          Surveillance Thresholds
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-xs text-muted font-mono">
          Loading administration records…
        </div>
      ) : (
        <>
          {/* SECTION 1: TRUSTED BANK KEYS */}
          {activeSection === 'keys' && (
            <Card className="bg-paper">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Key className="w-4 h-4 text-ink" aria-hidden="true" />
                  <CardTitle>Ed25519 Participant Public Key Directory</CardTitle>
                </div>
                <span className="text-xs text-muted">Canonical JSON Verification (RFC 8785)</span>
              </CardHeader>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-rule text-muted font-medium">
                      <th className="pb-2">Participant ID</th>
                      <th className="pb-2">Key ID</th>
                      <th className="pb-2">Public Key (Base64)</th>
                      <th className="pb-2">Valid From</th>
                      <th className="pb-2">Environment Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-rule">
                    {keys.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="py-4 text-center text-muted">
                          No participant keys registered.
                        </td>
                      </tr>
                    ) : (
                      keys.map((k) => (
                        <tr key={k.id}>
                          <td className="py-2.5 font-semibold text-ink">
                            {k.bank_id}
                          </td>
                          <td className="py-2.5 font-mono-numbers text-ink-2">{k.key_id}</td>
                          <td className="py-2.5 font-mono-numbers text-muted truncate max-w-xs" title={k.public_key}>
                            {k.public_key.slice(0, 32)}…
                          </td>
                          <td className="py-2.5 font-mono-numbers text-muted">{formatDate(k.added_at)}</td>
                          <td className="py-2.5">
                            {k.revoked_at ? (
                              <span className="px-2 py-0.5 rounded-pill bg-danger-bg border border-danger-border text-danger-fg text-xs font-medium">
                                Revoked
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded-pill bg-simbank-bg border border-simbank-border text-simbank-fg text-xs font-medium">
                                Active (Simulated Node)
                              </span>
                            )}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </Card>
          )}

          {/* SECTION 2: BANK CONTACTS & DOMAINS */}
          {activeSection === 'contacts' && (
            <Card className="bg-paper">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Mail className="w-4 h-4 text-ink" aria-hidden="true" />
                  <CardTitle>Authorized Commercial Bank Contacts & Domains</CardTitle>
                </div>
                <span className="text-xs text-muted">Official Dispatch Directory</span>
              </CardHeader>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-rule text-muted font-medium">
                      <th className="pb-2">Bank</th>
                      <th className="pb-2">Official Email</th>
                      <th className="pb-2">Domain</th>
                      <th className="pb-2">Nodal Officer</th>
                      <th className="pb-2">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-rule">
                    {contacts.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="py-4 text-center text-muted">
                          No bank contacts registered.
                        </td>
                      </tr>
                    ) : (
                      contacts.map((c) => (
                        <tr key={c.id}>
                          <td className="py-2.5 font-semibold text-ink">{c.bank}</td>
                          <td className="py-2.5 font-mono text-ink-2">{c.email || '-'}</td>
                          <td className="py-2.5 font-mono text-muted">{c.official_domain ? `@${c.official_domain}` : '-'}</td>
                          <td className="py-2.5 text-ink-2">{c.officer || '-'}</td>
                          <td className="py-2.5">
                            <span className="px-2 py-0.5 rounded-pill bg-success-bg border border-success-border text-success-fg text-xs font-medium">
                              Verified
                            </span>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </Card>
          )}

          {/* SECTION 3: SURVEILLANCE & PIPELINE THRESHOLDS */}
          {activeSection === 'settings' && (
            <Card className="bg-paper">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Sliders className="w-4 h-4 text-ink" aria-hidden="true" />
                  <CardTitle>Statutory Surveillance and Pipeline Parameters</CardTitle>
                </div>
                <span className="text-xs text-muted">AICTE Regulation Bureau Rules Engine</span>
              </CardHeader>

              <div className="space-y-4 text-xs max-w-lg">
                <div className="p-3 bg-paper-2 rounded-input border border-rule space-y-2">
                  <div className="flex items-center gap-2 text-ink font-semibold">
                    <ShieldCheck className="w-4 h-4 text-accent" />
                    <span>Active Regulatory Configuration</span>
                  </div>
                  <div className="space-y-1.5 font-mono text-xs text-ink-2">
                    <div>
                      Advance Alert Windows:{' '}
                      <strong className="text-ink">
                        {settings?.alert_windows_days?.join(', ') || '365, 180, 90, 30, 0'} days
                      </strong>
                    </div>
                    <div>
                      Default Expiring Threshold:{' '}
                      <strong className="text-ink">{settings?.expiring_within_days ?? 90} days</strong>
                    </div>
                    <div>
                      Renewal Action Window:{' '}
                      <strong className="text-ink">{settings?.renewal_window_days ?? 60} days</strong>
                    </div>
                    <div>
                      Unclaimed Flag Window:{' '}
                      <strong className="text-ink">{settings?.unclaimed_after_days ?? 90} days</strong>
                    </div>
                    <div>
                      Sweep Active:{' '}
                      <strong className="text-ink">{settings?.bank_status_sweep ? 'Enabled' : 'Disabled'}</strong>
                    </div>
                  </div>
                </div>

                <p className="text-xs text-muted">
                  Parameters reflect statutory holding mandates under APH Clause 1.4 and Section 7.7.
                </p>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  )
}
