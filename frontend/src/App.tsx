import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import { ClausePage, ContractPage } from './pages/ContractPages'
import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import {
  DashboardPage,
  HistoryPage,
  ProfilePage,
  UploadPage,
} from './pages/WorkspacePages'

function Workspace({ children }: { children: ReactNode }) {
  return <AppLayout>{children}</AppLayout>
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/dashboard" element={<Workspace><DashboardPage /></Workspace>} />
      <Route path="/upload" element={<Workspace><UploadPage /></Workspace>} />
      <Route path="/contracts/:id" element={<Workspace><ContractPage /></Workspace>} />
      <Route
        path="/contracts/:id/clauses/:clauseId"
        element={<Workspace><ClausePage /></Workspace>}
      />
      <Route path="/history" element={<Workspace><HistoryPage /></Workspace>} />
      <Route path="/profile" element={<Workspace><ProfilePage /></Workspace>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
