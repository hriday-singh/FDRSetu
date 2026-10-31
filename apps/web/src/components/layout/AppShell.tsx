import React, { useState, useEffect } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { api } from '@/api/client'
import {
  Shield,
  ClipboardCheck,
  Home,
  Calendar,
  BookOpen,
  Settings,
  Upload,
  List,
  Menu,
  X,
  Search,
  HandCoins,
  LogOut,
  type LucideIcon,
} from 'lucide-react'
import { useAuth } from '@/auth/AuthContext'
import type { Role } from '@/api/types'
import { label } from '@/lib/labels'
import { cn } from '@/lib/utils'

interface NavItem {
  to: string
  label: string
  icon: LucideIcon
  /** Path prefix that marks the item active, when it differs from `to`. */
  match?: string
  /** Dashboard count shown as a badge. */
  count?: string
}

const INSTITUTION_NAV: NavItem[] = [
  { to: '/', label: 'My deposits', icon: Home },
  { to: '/submit', label: 'Add a deposit', icon: Upload },
  { to: '/release/new', label: 'Release a deposit', icon: HandCoins, match: '/release' },
]

const STAFF_NAV: NavItem[] = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/queues/needs-review', label: 'Review queue', icon: ClipboardCheck, match: '/queues', count: 'pending' },
  { to: '/instruments', label: 'All deposits', icon: List },
  { to: '/calendar', label: 'Maturing soon', icon: Calendar },
  { to: '/release-desk', label: 'Releases', icon: HandCoins, count: 'release_requested' },
]

const ADMIN_NAV: NavItem[] = [
  ...STAFF_NAV,
  { to: '/admin', label: 'Settings', icon: Settings },
  { to: '/rules', label: 'Rules', icon: BookOpen },
]

function navFor(role: Role | undefined): NavItem[] {
  if (role === 'institution') return INSTITUTION_NAV
  if (role === 'admin') return ADMIN_NAV
  return STAFF_NAV
}

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, signOut } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [counts, setCounts] = useState<Record<string, number>>({})

  const isStaff = !!user && user.role !== 'institution'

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
    navigate(`/instruments?search=${encodeURIComponent(searchQuery.trim())}`)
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
            className="p-1 rounded-xs text-ink-2 hover:text-ink hover:bg-paper-2 active:bg-paper-3 focus-visible:outline-2 focus-visible:outline-accent md:hidden transition-colors"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" aria-hidden="true" /> : <Menu className="w-5 h-5" aria-hidden="true" />}
          </button>

          <Link
            to="/"
            className="flex items-center gap-2.5 rounded-xs focus-visible:outline-2 focus-visible:outline-accent"
          >
            <div className="w-7 h-7 rounded-xs bg-ink flex items-center justify-center text-paper shadow-key">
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

        {/* Quick search (staff) */}
        {isStaff && (
        <form
          onSubmit={handleSearchSubmit}
          className="hidden sm:flex items-center border border-muted rounded-input px-3 py-1.5 bg-paper-2 hover:bg-paper focus-within:bg-paper focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/20 transition-colors w-80"
        >
          <Search className="w-3.5 h-3.5 text-muted mr-2 shrink-0" aria-hidden="true" />
          <input
            type="text"
            placeholder="Find a deposit by number"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full text-xs outline-none bg-transparent placeholder:text-muted text-ink"
            aria-label="Search cases and instruments"
          />
          <kbd className="text-[11px] font-mono border border-rule-2 px-1.5 py-0.5 rounded-xs bg-paper-3 text-ink-2 shrink-0 select-none">
            Enter
          </kbd>
        </form>
        )}

        {/* Right Header Status & User Profile */}
        <div className="flex items-center gap-3">
          {/* Active User Information & Role */}
          <div className="text-right hidden sm:block">
            <div className="flex items-center justify-end gap-1.5">
              <span className="text-xs font-semibold text-ink block leading-tight">
                {user?.name ?? 'Guest User'}
              </span>
              <span className="text-[11px] px-1.5 py-0.5 rounded-xs bg-paper-3 text-ink-2 font-medium">
                {label(user?.role)}
              </span>
            </div>
            <span className="text-xs text-muted block leading-tight">
              {user?.institutionName ?? user?.unit ?? ''}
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
          <nav className="px-3 space-y-0.5 overflow-y-auto" aria-label="Main">
            {navFor(user?.role).map((item) => (
              <SidebarLink
                key={item.to}
                to={item.to}
                icon={item.icon}
                label={item.label}
                active={item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.match ?? item.to)}
                badge={item.count && counts[item.count] ? String(counts[item.count]) : undefined}
              />
            ))}
          </nav>

          {/* Sidebar Footer */}
          <div className="px-4 pt-3 border-t border-rule text-xs text-muted">
            <p className="text-[11px] text-muted">AICTE security deposits</p>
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
