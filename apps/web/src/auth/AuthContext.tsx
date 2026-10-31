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
        const token = api.getAccessToken()
        if (token) {
          const me = await api.getCurrentUser()
          setUser(me)
        } else {
          // Attempt silent session recovery via cookie refresh
          const restored = await api.request<{
            access_token: string
            user: {
              id: number
              name: string
              email: string
              role: string
              unit: string | null
              institution_id: number | null
            }
          }>('/auth/refresh', { method: 'POST', credentials: 'include' }).catch(() => null)

          if (restored?.access_token) {
            api.setAccessToken(restored.access_token)
            setUser({
              id: restored.user.id,
              name: restored.user.name,
              email: restored.user.email,
              role: restored.user.role as Role,
              unit: restored.user.unit,
              institutionId: restored.user.institution_id,
            })
          }
        }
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
