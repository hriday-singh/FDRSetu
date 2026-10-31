import { describe, it, expect } from 'vitest'
import { SEED_ACCOUNTS } from '../auth/demoUsers'

describe('Authentication Personas', () => {
  it('defines valid synthetic personas for all regulatory workbench roles', () => {
    const roles = Object.keys(SEED_ACCOUNTS)
    expect(roles).toContain('institution')
    expect(roles).toContain('scrutiny')
    expect(roles).toContain('approver')
    expect(roles).toContain('approval_bureau')
    expect(roles).toContain('admin')
    expect(roles).toContain('auditor')
  })

  it('assigns correct email and label for institution and scrutiny', () => {
    expect(SEED_ACCOUNTS.institution.email).toBe('institution@fdrsetu.test')
    expect(SEED_ACCOUNTS.scrutiny.email).toBe('scrutiny@fdrsetu.test')
    expect(SEED_ACCOUNTS.approver.email).toBe('approver@fdrsetu.test')
  })
})
