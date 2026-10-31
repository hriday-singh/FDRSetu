import type { Role } from '@/api/types'

export const SEED_ACCOUNTS: Record<Role, { email: string; label: string; unit: string | null }> = {
  institution: {
    email: 'institution@fdrsetu.test',
    label: 'Synthetic Institute of Technology',
    unit: 'Western Regional Office',
  },
  scrutiny: {
    email: 'scrutiny@fdrsetu.test',
    label: 'Scrutiny Officer (AICTE)',
    unit: 'Regulation Bureau (Scrutiny Cell)',
  },
  approver: {
    email: 'approver@fdrsetu.test',
    label: 'Approving Officer (AICTE)',
    unit: 'AICTE Approval Authority',
  },
  clearance: {
    email: 'pgrc@fdrsetu.test',
    label: 'PGRC Clearance Desk',
    unit: 'pgrc',
  },
  approval_bureau: {
    email: 'bureau@fdrsetu.test',
    label: 'Approval Bureau',
    unit: 'Approval Bureau Central',
  },
  council: {
    email: 'council@fdrsetu.test',
    label: 'AICTE Council Desk',
    unit: 'Finance & Council',
  },
  admin: {
    email: 'admin@fdrsetu.test',
    label: 'Bureau Administrator',
    unit: 'Regulation Bureau HQ',
  },
  auditor: {
    email: 'auditor@fdrsetu.test',
    label: 'Statutory Compliance Auditor',
    unit: 'CAG & Statutory Audit Cell',
  },
}
