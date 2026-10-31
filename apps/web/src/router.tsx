import { createBrowserRouter, Navigate } from 'react-router-dom'
import { RequireAuth, RequireRole } from '@/components/layout/RequireAuth'
import type { Role } from '@/api/types'
import { LoginView } from '@/features/auth/LoginView'
import { DashboardView } from '@/features/dashboard/DashboardView'
import { QueuesView } from '@/features/queues/QueuesView'
import { InstrumentsView } from '@/features/instruments/InstrumentsView'
import { AddDepositView } from '@/features/submit/AddDepositView'
import { SubmitRenewalView } from '@/features/submit/SubmitRenewalView'
import { DepositView } from '@/features/deposits/DepositView'
import { CaseScrutinyView } from '@/features/cases/CaseScrutinyView'
import { InstitutionProfileView } from '@/features/institutions/InstitutionProfileView'
import { CalendarView } from '@/features/calendar/CalendarView'
import { ReleaseNewView } from '@/features/release/ReleaseNewView'
import { ReleaseDeskView } from '@/features/release/ReleaseDeskView'
import { RulesExplorerView } from '@/features/rules/RulesExplorerView'
import { AdminConsoleView } from '@/features/admin/AdminConsoleView'
import { TestLabView } from '@/features/lab/TestLabView'

const STAFF: Role[] = ['scrutiny', 'approver', 'clearance', 'approval_bureau', 'council', 'admin', 'auditor']

const staff = (el: React.ReactNode) => <RequireRole roles={STAFF}>{el}</RequireRole>
const institution = (el: React.ReactNode) => <RequireRole roles={['institution']}>{el}</RequireRole>
const admin = (el: React.ReactNode) => <RequireRole roles={['admin']}>{el}</RequireRole>

export const router = createBrowserRouter([
  { path: '/login', element: <LoginView /> },
  {
    path: '/',
    element: <RequireAuth />,
    children: [
      { index: true, element: <DashboardView /> },

      // Institution
      { path: 'submit', element: institution(<AddDepositView />) },
      { path: 'submit/online', element: <Navigate to="/submit?type=online" replace /> },
      { path: 'submit/legacy', element: <Navigate to="/submit?type=existing" replace /> },
      { path: 'submit/renewal/:id', element: institution(<SubmitRenewalView />) },
      { path: 'deposits/:id', element: institution(<DepositView />) },
      { path: 'release/new', element: institution(<ReleaseNewView />) },

      // Staff
      { path: 'queues/:queue', element: staff(<QueuesView />) },
      { path: 'instruments', element: staff(<InstrumentsView />) },
      { path: 'cases/:id', element: staff(<CaseScrutinyView />) },
      { path: 'institutions/:id', element: staff(<InstitutionProfileView />) },
      { path: 'calendar', element: staff(<CalendarView />) },
      { path: 'release-desk', element: staff(<ReleaseDeskView />) },

      // Admin
      { path: 'admin/*', element: admin(<AdminConsoleView />) },
      { path: 'rules', element: admin(<RulesExplorerView />) },
      { path: 'test-lab', element: admin(<TestLabView />) },

      { path: '*', element: <Navigate to="/" replace /> },
    ],
  },
])
