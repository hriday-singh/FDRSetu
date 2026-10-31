import React, { useState, useEffect } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { api } from '@/api/client'
import {
  Shield,
  FileCheck2,
  FolderSync,
  Building2,
  Calendar,
  BookOpen,
  Sliders,
  FlaskConical,
  Upload,
  Layers,
  Menu,
  X,
  Search,
  ExternalLink,
  LogOut
} from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import { cn } from '@/lib/utils'

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, signOut } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [counts, setCounts] = useState<Record<string, number>>({})

  const isInstitution = user?.role === 'institution'
  const isOfficerOrAdmin = !!user && user.role !== 'institution'

  useEffect(() => {
    if (!user) return
    let ignore = false
    void api.getDashboardCounts().then((data) => {
      if (!ignore) setCounts(data)
    }).catch(() => {})
    return () => {
      ignore = true
    }
  }, [user])

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!searchQuery.trim()) return
    const q = searchQuery.trim().toUpperCase()
    const digits = q.replace(/[^0-9]/g, '')
    if (digits) {
      navigate(`/cases/${digits}`)
    } else {
      navigate(`/instruments?search=${encodeURIComponent(searchQuery)}`)
    }
    setSearchQuery('')
  }

  return (
    <div className="min-h-screen flex flex-col bg-paper text-ink">
      {/* Top Header */}
      <header className="h-14 border-b border-rule bg-paper sticky top-0 z-40 flex items-center justify-between px-4 sm:px-6 select-none">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-1 rounded text-ink-2 hover:text-ink hover:bg-paper-2 active:bg-paper-3 focus-visible:outline-2 focus-visible:outline-accent md:hidden transition-colors"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" aria-hidden="true" /> : <Menu className="w-5 h-5" aria-hidden="true" />}
          </button>

          <Link
            to="/"
            className="flex items-center gap-2.5 rounded focus-visible:outline-2 focus-visible:outline-accent"
          >
            <div className="w-7 h-7 rounded bg-ink flex items-center justify-center text-paper shadow-key">
              <Shield className="w-4 h-4" aria-hidden="true" />
            </div>
            <div>
              <span className="text-sm font-semibold tracking-tight text-ink block leading-none font-display">
                FDR SETU
              </span>
              <span className="text-xs text-muted block leading-tight">
                AICTE Regulation Bureau
              </span>
            </div>
          </Link>
        </div>

        {/* Global Quick Search */}
        <form
          onSubmit={handleSearchSubmit}
          className="hidden sm:flex items-center border border-muted rounded-input px-3 py-1.5 bg-paper-2 hover:bg-paper focus-within:bg-paper focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20 transition-colors w-80"
        >
          <Search className="w-3.5 h-3.5 text-muted mr-2 shrink-0" aria-hidden="true" />
          <input
            type="text"
            placeholder="Search Case ID, Instrument, Institute…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full text-xs outline-none bg-transparent placeholder:text-muted text-ink"
            aria-label="Search cases and instruments"
          />
          <kbd className="text-[11px] font-mono border border-rule-2 px-1.5 py-0.5 rounded bg-paper-3 text-ink-2 shrink-0 select-none">
            Enter
          </kbd>
        </form>

        {/* Right Header Status & User Profile */}
        <div className="flex items-center gap-3">
          {/* SimBank Indicator */}
          <div className="hidden lg:flex items-center gap-2 px-2.5 py-1 rounded-pill bg-simbank-bg border border-simbank-border text-simbank-fg text-xs font-mono-numbers">
            <span className="w-2 h-2 rounded-full bg-accent motion-safe:animate-pulse" aria-hidden="true" />
            <span>SimBank Protocol (Port 8001)</span>
          </div>

          {/* Active User Information & Role */}
          <div className="text-right hidden sm:block">
            <div className="flex items-center justify-end gap-1.5">
              <span className="text-xs font-semibold text-ink block leading-tight">
                {user?.name ?? 'Guest User'}
              </span>
              <span className="text-[11px] px-1.5 py-0.5 rounded bg-paper-3 text-ink-2 font-medium">
                {user?.role ?? 'None'}
              </span>
            </div>
            <span className="text-xs text-muted block leading-tight">
              {user?.unit ?? ''}
            </span>
          </div>

          {/* Sign Out Action */}
          <button
            type="button"
            onClick={() => {
              signOut()
              navigate('/login')
            }}
            className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-input border border-rule bg-paper hover:bg-paper-2 active:bg-paper-3 text-ink-2 hover:text-ink focus-visible:outline-2 focus-visible:outline-accent transition-colors"
            title="Sign out and switch role"
          >
            <LogOut className="w-3.5 h-3.5 text-muted" aria-hidden="true" />
            <span className="hidden md:inline">Sign out</span>
          </button>
        </div>
      </header>

      {/* Main App Container */}
      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar Navigation */}
        <aside
          className={cn(
            'w-60 border-r border-rule bg-paper flex flex-col justify-between py-4 select-none shrink-0',
            'fixed inset-y-14 left-0 z-30 transition-transform md:translate-x-0 md:static md:inset-auto',
            mobileMenuOpen ? 'translate-x-0 shadow-card' : '-translate-x-full md:shadow-none'
          )}
        >
          <div className="px-3 space-y-6 overflow-y-auto">
            {/* Group 1: Workspace */}
            <div>
              <div className="text-xs font-medium text-muted px-2.5 mb-1.5">
                Workspace
              </div>
              <nav className="space-y-0.5">
                <SidebarLink to="/" icon={Layers} label="Dashboard" active={location.pathname === '/'} />
                
                {isOfficerOrAdmin && (
                  <>
                    <SidebarLink
                      to="/queues/needs-correction"
                      icon={FolderSync}
                      label="Triage queues"
                      active={location.pathname.startsWith('/queues')}
                      badge={counts['pending'] !== undefined ? String(counts['pending']) : undefined}
                    />
                    <SidebarLink
                      to="/cases/1"
                      icon={FileCheck2}
                      label="Case scrutiny"
                      active={location.pathname.startsWith('/cases')}
                    />
                    <SidebarLink
                      to="/release-desk"
                      icon={ExternalLink}
                      label="Release desk"
                      active={location.pathname === '/release-desk'}
                      badge={counts['release_requested'] !== undefined ? String(counts['release_requested']) : undefined}
                    />
                  </>
                )}

                {isInstitution && (
                  <>
                    <SidebarLink
                      to="/submit/online"
                      icon={Upload}
                      label="New online deposit"
                      active={location.pathname === '/submit/online'}
                    />
                    <SidebarLink
                      to="/submit/legacy"
                      icon={FileCheck2}
                      label="Submit legacy FDR"
                      active={location.pathname === '/submit/legacy'}
                    />
                    <SidebarLink
                      to="/release/new"
                      icon={ExternalLink}
                      label="Request release"
                      active={location.pathname === '/release/new'}
                    />
                  </>
                )}
              </nav>
            </div>

            {/* Group 2: Registers & Records */}
            <div>
              <div className="text-xs font-medium text-muted px-2.5 mb-1.5">
                Registers
              </div>
              <nav className="space-y-0.5">
                <SidebarLink
                  to="/instruments"
                  icon={Shield}
                  label="Master instruments"
                  active={location.pathname === '/instruments'}
                />
                <SidebarLink
                  to="/institutions/1-4829104"
                  icon={Building2}
                  label="Institution 360"
                  active={location.pathname.startsWith('/institutions')}
                />
                <SidebarLink
                  to="/calendar"
                  icon={Calendar}
                  label="Maturity calendar"
                  active={location.pathname === '/calendar'}
                />
              </nav>
            </div>

            {/* Group 3: Governance & Administration */}
            <div>
              <div className="text-xs font-medium text-muted px-2.5 mb-1.5">
                Governance
              </div>
              <nav className="space-y-0.5">
                <SidebarLink
                  to="/rules"
                  icon={BookOpen}
                  label="Rules explorer"
                  active={location.pathname === '/rules'}
                />
                {isOfficerOrAdmin && (
                  <>
                    <SidebarLink
                      to="/admin"
                      icon={Sliders}
                      label="Admin and keys"
                      active={location.pathname === '/admin'}
                    />
                    <SidebarLink
                      to="/test-lab"
                      icon={FlaskConical}
                      label="Synthetic test lab"
                      active={location.pathname === '/test-lab'}
                    />
                  </>
                )}
              </nav>
            </div>
          </div>

          {/* Sidebar Footer */}
          <div className="px-4 pt-3 border-t border-rule text-xs text-muted">
            <p className="font-semibold text-ink-2">SIH 2026 Problem SIH26265</p>
            <p className="text-[11px] text-muted">AICTE Security Deposit Portal</p>
          </div>
        </aside>

        {/* Mobile Backdrop */}
        {mobileMenuOpen && (
          <div
            className="fixed inset-0 z-20 bg-graphite/40 md:hidden"
            onClick={() => setMobileMenuOpen(false)}
            aria-hidden="true"
          />
        )}

        {/* Primary Page Content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto w-full overflow-y-auto overflow-x-clip">
          {children}
        </main>
      </div>
    </div>
  )
}

function SidebarLink({
  to,
  icon: Icon,
  label,
  active,
  badge,
}: {
  to: string
  icon: React.ComponentType<{ className?: string; 'aria-hidden'?: boolean | 'true' | 'false' }>
  label: string
  active: boolean
  badge?: string
}) {
  return (
    <Link
      to={to}
      className={cn(
        'flex items-center justify-between px-2.5 py-2 text-xs font-medium rounded-input transition-colors focus-visible:outline-2 focus-visible:outline-accent',
        active
          ? 'bg-paper-2 text-ink font-semibold border-l-2 border-accent pl-2'
          : 'text-ink-2 hover:text-ink hover:bg-paper-2 active:bg-paper-3'
      )}
    >
      <div className="flex items-center gap-2.5 truncate">
        <Icon className={cn('w-4 h-4 shrink-0', active ? 'text-accent' : 'text-muted')} aria-hidden="true" />
        <span className="truncate">{label}</span>
      </div>
      {badge && (
        <span className="px-1.5 py-0.5 rounded-pill text-[11px] font-mono-numbers bg-paper-3 text-ink-2 font-medium">
          {badge}
        </span>
      )}
    </Link>
  )
}
