import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Shield, AlertCircle } from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { SEED_ACCOUNTS } from '@/auth/demoUsers'
import type { Role } from '@/api/types'
import { Card } from '@/components/ui/Card'

export const LoginView: React.FC = () => {
  const { signIn, switchRole } = useAuth()
  const navigate = useNavigate()

  const [identifier, setIdentifier] = useState('scrutiny@fdrsetu.test')
  const [password, setPassword] = useState('SyntheticPass2026!')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await signIn(identifier, password)
      navigate('/')
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Login failed. Please verify credentials.'
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  const handleQuickDemo = async (role: Role) => {
    setError(null)
    setSubmitting(true)
    try {
      await switchRole(role)
      navigate('/')
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Demo login failed.'
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-paper flex flex-col justify-center items-center p-4">
      <div className="w-full max-w-md space-y-6">
        {/* Brand Header */}
        <div className="text-center space-y-1">
          <div className="w-10 h-10 rounded-input bg-accent flex items-center justify-center text-accent-ink mx-auto shadow-card">
            <Shield className="w-5 h-5" />
          </div>
          <h1 className="mx-auto text-xl font-display font-bold tracking-tight text-ink">
            FDR SETU
          </h1>
          <p className="text-xs text-graphite">
            AICTE Regulation Bureau | Security Deposit Portal
          </p>
        </div>

        {/* Login Box */}
        <Card className="p-6 space-y-5">
          <div className="flex border-b border-rule pb-3 justify-between items-center">
            <span className="text-xs font-semibold font-display text-ink">
              Official access
            </span>
            <span className="text-[11px] font-mono text-graphite">SIH 2026</span>
          </div>

          {error && (
            <div className="p-3 bg-error-bg border border-error-rule rounded-xs text-xs text-error-ink flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-error-ink shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSignIn} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-graphite mb-1">
                Staff or registered email
              </label>
              <input
                type="email"
                required
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                className="w-full text-xs font-mono rounded-input border border-rule p-2 text-ink bg-paper outline-none hover:border-rule-2 focus:border-accent focus:ring-1 focus:ring-accent focus-visible:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-graphite mb-1">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full text-xs font-mono rounded-input border border-rule p-2 text-ink bg-paper outline-none hover:border-rule-2 focus:border-accent focus:ring-1 focus:ring-accent focus-visible:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2 bg-accent hover:bg-accent-deep disabled:opacity-50 text-accent-ink text-xs font-medium rounded-input flex items-center justify-center gap-1.5 transition-colors shadow-card cursor-pointer focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent"
            >
              <span>{submitting ? 'Authenticating…' : 'Sign in to workbench'}</span>
            </button>
          </form>

          {/* Quick Demo Switcher */}
          <div className="pt-2 border-t border-rule space-y-2">
            <span className="text-[11px] font-medium text-graphite block">
              Quick role switch (synthetic seed data)
            </span>
            <div className="grid grid-cols-2 gap-1.5">
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleQuickDemo('admin')}
                className="px-2 py-2 text-xs font-mono text-left bg-paper-2 hover:bg-paper-3 border border-rule rounded-xs text-ink transition-colors truncate focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent cursor-pointer"
                title={SEED_ACCOUNTS.admin.email}
              >
                admin
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleQuickDemo('approver')}
                className="px-2 py-2 text-xs font-mono text-left bg-paper-2 hover:bg-paper-3 border border-rule rounded-xs text-ink transition-colors truncate focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent cursor-pointer"
                title={SEED_ACCOUNTS.approver.email}
              >
                approver
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleQuickDemo('institution')}
                className="px-2 py-2 text-xs font-mono text-left bg-paper-2 hover:bg-paper-3 border border-rule rounded-xs text-ink transition-colors truncate focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent cursor-pointer"
                title={SEED_ACCOUNTS.institution.email}
              >
                institution
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleQuickDemo('scrutiny')}
                className="px-2 py-2 text-xs font-mono text-left bg-paper-2 hover:bg-paper-3 border border-rule rounded-xs text-ink transition-colors truncate focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accent cursor-pointer"
                title={SEED_ACCOUNTS.scrutiny.email}
              >
                scrutiny
              </button>
            </div>
          </div>
        </Card>

        {/* Legal Disclaimer Notice */}
        <p className="text-xs text-center text-muted leading-normal">
          Statutory compliance portal for AICTE Regulation Bureau. All sample institutions and data
          are synthetic. SimBank is a simulated bank environment.
        </p>
      </div>
    </div>
  )
}
