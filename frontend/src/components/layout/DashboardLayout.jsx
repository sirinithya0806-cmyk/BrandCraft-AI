import { useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Sidebar from './Sidebar'
import Navbar from './Navbar'

const routeMeta = {
  '/': { title: 'BrandCraft Dashboard', subtitle: 'Atelier' },
  '/identity': { title: 'AI Brand Identity', subtitle: 'Signature' },
  '/content': { title: 'AI Content Studio', subtitle: 'Editorial' },
  '/visuals': { title: 'Visual & Logo Atelier', subtitle: 'Gallery' },
  '/campaigns': { title: 'Marketing Campaigns', subtitle: 'Launch' },
  '/design-lab': { title: 'Moodboard, Packaging & Web', subtitle: 'Craft' },
  '/strategy': { title: 'Strategy, Audit & Growth', subtitle: 'Counsel' },
  '/insights': { title: 'Sentiment & Multilingual', subtitle: 'Voices' },
  '/assistant': { title: 'AI Branding Chatbot', subtitle: 'Oracle' },
  '/knowledge-base': { title: 'RAG Knowledge Base', subtitle: 'Archive' },
  '/projects': { title: 'Brand Projects', subtitle: 'Portfolio' },
  '/exports': { title: 'Package Export', subtitle: 'Dossier' },
  '/settings': { title: 'Studio Settings', subtitle: 'Config' },
}

/**
 * Shared responsive shell containing the Sidebar, Navbar, and routed page outlet.
 */
export default function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { pathname } = useLocation()
  const meta = routeMeta[pathname] || {
    title: 'BrandCraft Studio',
    subtitle: 'Workspace',
  }

  return (
    <div className="flex min-h-screen bg-[#faf7f8] text-zinc-900">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          title={meta.title}
          subtitle={meta.subtitle}
          onOpenSidebar={() => setSidebarOpen(true)}
        />

        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
