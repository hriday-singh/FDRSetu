import { createBrowserRouter, Navigate, Outlet } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { LoginView } from '@/features/auth/LoginView'
import { DashboardView } from '@/features/dashboard/DashboardView'
import { QueuesView } from '@/features/queues/QueuesView'
import { InstrumentsView } from '@/features/instruments/InstrumentsView'
import { SubmitOnlineView } from '@/features/submit/SubmitOnlineView'
import { SubmitLegacyView } from '@/features/submit/SubmitLegacyView'
import { SubmitRenewalView } from '@/features/submit/SubmitRenewalView'
import { CaseScrutinyView } from '@/features/cases/CaseScrutinyView'
import { InstitutionProfileView } from '@/features/institutions/InstitutionProfileView'
import { CalendarView } from '@/features/calendar/CalendarView'
import { ReleaseNewView } from '@/features/release/ReleaseNewView'
import { ReleaseDeskView } from '@/features/release/ReleaseDeskView'
import { RulesExplorerView } from '@/features/rules/RulesExplorerView'
import { AdminConsoleView } from '@/features/admin/AdminConsoleView'
import { TestLabView } from '@/features/lab/TestLabView'

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginView />,
  },
  {
    path: '/',
    element: (
      <AppShell>
        <Outlet />
      </AppShell>
    ),
    children: [
      {
        index: true,
        element: <DashboardView />,
      },
      {
        path: 'queues/:queue',
        element: <QueuesView />,
      },
      {
        path: 'instruments',
        element: <InstrumentsView />,
      },
      {
        path: 'submit/online',
        element: <SubmitOnlineView />,
      },
      {
        path: 'submit/legacy',
        element: <SubmitLegacyView />,
      },
      {
        path: 'submit/renewal/:id',
        element: <SubmitRenewalView />,
      },
      {
        path: 'cases/:id',
        element: <CaseScrutinyView />,
      },
      {
        path: 'institutions/:id',
        element: <InstitutionProfileView />,
      },
      {
        path: 'calendar',
        element: <CalendarView />,
      },
      {
        path: 'release/new',
        element: <ReleaseNewView />,
      },
      {
        path: 'release-desk',
        element: <ReleaseDeskView />,
      },
      {
        path: 'rules',
        element: <RulesExplorerView />,
      },
      {
        path: 'admin/*',
        element: <AdminConsoleView />,
      },
      {
        path: 'test-lab',
        element: <TestLabView />,
      },
      {
        path: '*',
        element: <Navigate to="/" replace />,
      },
    ],
  },
])
