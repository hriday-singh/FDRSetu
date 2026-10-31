import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import type { Role, UserSession } from '@/api/types'
import { api } from '@/api/client'
import { SEED_ACCOUNTS } from './demoUsers'

interface AuthContextType {
  user: UserSession | null
  loading: boolean
  signIn: (email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
  switchRole: (role: Role) => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

const DEFAULT_DEMO_PASSWORD = import.meta.env.VITE_SEED_PASSWORD || 'SyntheticPass2026!'

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserSession | null>(null)
  const [loading, setLoading] = useState(true)

  const handleUnauthorized = useCallback(() => {
    setUser(null)
    localStorage.removeItem('fdr_active_user')
  }, [])

  useEffect(() => {
    api.setOnUnauthorized(handleUnauthorized)

    async function initAuth() {
      try {
        // No token after a reload: /auth/me 401s once and the client's shared, de-duplicated
        // cookie refresh recovers it. A direct /auth/refresh here raced under StrictMode and
        // the rotated refresh token revoked the session.
        setUser(await api.getCurrentUser())
      } catch {
        setUser(null)
      } finally {
        setLoading(false)
      }
    }

    initAuth()
  }, [handleUnauthorized])

  const signIn = async (email: string, password: string) => {
    const res = await api.login(email, password)
    setUser(res.user)
    localStorage.setItem('fdr_active_user', JSON.stringify(res.user))
  }

  const signOut = async () => {
    try {
      await api.logout()
    } finally {
      setUser(null)
      localStorage.removeItem('fdr_active_user')
    }
  }

  const switchRole = async (targetRole: Role) => {
    const account = SEED_ACCOUNTS[targetRole]
    if (account) {
      await signIn(account.email, DEFAULT_DEMO_PASSWORD)
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, signIn, signOut, switchRole }}>
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
