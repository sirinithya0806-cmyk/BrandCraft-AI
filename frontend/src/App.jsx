import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { Loader2, Settings } from 'lucide-react'
import { AuthProvider, useAuth } from './context/AuthContext'
import { DashboardLayout } from './components'
import {
  BrandIdentityPage,
  BrandStrategyPage,
  CampaignStudioPage,
  ChatbotPage,
  ContentStudioPage,
  Dashboard,
  DesignLabPage,
  InsightsMultilingualPage,
  KnowledgeBasePage,
  LoginPage,
  PackageExportPage,
  ProjectsPage,
  StudioModulePage,
  VisualStudioPage,
} from './pages'

function ProtectedShell() {
  const { isAuthenticated, loading } = useAuth()

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#faf7f8]">
        <div className="flex items-center gap-2.5 text-sm font-semibold text-burgundy-800">
          <Loader2 className="h-5 w-5 animate-spin" />
          Loading your BrandCraft workspace...
        </div>
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <DashboardLayout />
}

function PublicLoginRoute() {
  const { isAuthenticated, loading } = useAuth()
  if (loading) return null
  if (isAuthenticated) return <Navigate to="/" replace />
  return <LoginPage />
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Toaster position="top-right" />
        <Routes>
          <Route path="/login" element={<PublicLoginRoute />} />
          <Route path="/" element={<ProtectedShell />}>
            <Route index element={<Dashboard />} />
            <Route path="identity" element={<BrandIdentityPage />} />
            <Route path="content" element={<ContentStudioPage />} />
            <Route path="visuals" element={<VisualStudioPage />} />
            <Route path="campaigns" element={<CampaignStudioPage />} />
            <Route path="design-lab" element={<DesignLabPage />} />
            <Route path="strategy" element={<BrandStrategyPage />} />
            <Route path="insights" element={<InsightsMultilingualPage />} />
            <Route path="assistant" element={<ChatbotPage />} />
            <Route path="knowledge-base" element={<KnowledgeBasePage />} />
            <Route path="projects" element={<ProjectsPage />} />
            <Route path="exports" element={<PackageExportPage />} />
            <Route
              path="settings"
              element={
                <StudioModulePage
                  title="Studio Settings"
                  cursiveSubtitle="Config"
                  description="Manage your BrandCraft workspace preferences and connected platform authorizations."
                  plannedEndpoints="Account & Connected Channels"
                  icon={Settings}
                  highlights={[
                    {
                      label: 'Workspace Security',
                      detail: 'Protected by bcrypt password hashing and signed JWT sessions.',
                    },
                    {
                      label: 'Connected Channels',
                      detail: 'Official Meta OAuth for Instagram Professional and Facebook Pages.',
                    },
                    {
                      label: 'Brand Storage',
                      detail: 'All identities, visuals, packaging, and evaluations persist in SQLite.',
                    },
                  ]}
                />
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
