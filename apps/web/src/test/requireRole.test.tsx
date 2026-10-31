import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import type { Role } from '@/api/types'

const mockUser: { role: Role } = { role: 'institution' }
vi.mock('@/auth/AuthContext', () => ({ useAuth: () => ({ user: mockUser }) }))

const { RequireRole } = await import('@/components/layout/RequireAuth')

function renderAt(role: Role) {
  mockUser.role = role
  render(
    <MemoryRouter initialEntries={['/cases/1']}>
      <Routes>
        <Route path="/" element={<p>Home</p>} />
        <Route
          path="/cases/:id"
          element={
            <RequireRole roles={['scrutiny']}>
              <p>Case page</p>
            </RequireRole>
          }
        />
      </Routes>
    </MemoryRouter>
  )
}

describe('RequireRole', () => {
  it('sends a role that cannot use the page home instead of showing an error', () => {
    renderAt('institution')
    expect(screen.getByText('Home')).toBeTruthy()
    expect(screen.queryByText('Case page')).toBeNull()
  })

  it('shows the page to an allowed role', () => {
    renderAt('scrutiny')
    expect(screen.getByText('Case page')).toBeTruthy()
  })
})
