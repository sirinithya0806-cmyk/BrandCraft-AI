import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Sparkles,
  PenTool,
  Image,
  Megaphone,
  Palette,
  Swords,
  Languages,
  Bot,
  BookOpen,
  FolderKanban,
  Download,
  Settings,
  X,
  Crown,
} from 'lucide-react'

const navItems = [
  { label: 'Dashboard', to: '/', icon: LayoutDashboard },
  { label: 'Brand Identity', to: '/identity', icon: Sparkles },
  { label: 'Content Studio', to: '/content', icon: PenTool },
  { label: 'Visuals & Logo Refine', to: '/visuals', icon: Image },
  { label: 'Campaign Generator', to: '/campaigns', icon: Megaphone },
  { label: 'Moodboard & Packaging', to: '/design-lab', icon: Palette },
  { label: 'Strategy & Audit', to: '/strategy', icon: Swords },
  { label: 'Sentiment & Languages', to: '/insights', icon: Languages },
  { label: 'AI Chatbot', to: '/assistant', icon: Bot },
  { label: 'Knowledge Base', to: '/knowledge-base', icon: BookOpen },
  { label: 'Brand Projects', to: '/projects', icon: FolderKanban },
  { label: 'Package Export', to: '/exports', icon: Download },
  { label: 'Settings', to: '/settings', icon: Settings },
]

/**
 * Reusable responsive sidebar with burgundy, gold, and black luxury styling.
 */
export default function Sidebar({ isOpen, onClose }) {
  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-xs lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-72 flex-col border-r border-gold-500/25 bg-gradient-to-b from-[#0b0a0d] via-[#260711] to-[#420a1b] text-white shadow-2xl transition-transform duration-300 ease-in-out lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand header */}
        <div className="flex items-center justify-between border-b border-gold-500/20 px-6 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold-400/50 bg-gradient-to-br from-burgundy-700 to-black shadow-lg shadow-gold-500/10">
              <Crown className="h-5 w-5 text-gold-400" />
            </div>
            <div>
              <div className="flex items-baseline gap-1 leading-none">
                <span className="font-bodoni-bold text-2xl tracking-tight text-white">
                  Brand
                </span>
                <span className="font-brand-cursive text-3xl text-gold-400">
                  Craft
                </span>
              </div>
              <p className="mt-0.5 text-[11px] font-medium tracking-widest text-gold-200/75 uppercase">
                GenAI Studio
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-gold-200/80 hover:bg-white/10 hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation links */}
        <nav className="flex-1 space-y-1.5 overflow-y-auto px-4 py-6">
          <p className="mb-3 px-3 text-[11px] font-semibold tracking-widest text-gold-300/70 uppercase">
            Creative Suite
          </p>

          {navItems.map(({ label, to, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? 'border border-gold-400/50 bg-gradient-to-r from-gold-500/20 via-burgundy-700/60 to-transparent text-gold-200 shadow-md shadow-black/30'
                    : 'text-zinc-300 hover:bg-white/8 hover:text-gold-200'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={`h-4.5 w-4.5 shrink-0 transition-colors ${
                      isActive
                        ? 'text-gold-400'
                        : 'text-zinc-400 group-hover:text-gold-300'
                    }`}
                  />
                  <span className="truncate">{label}</span>
                  {isActive && (
                    <span className="ml-auto h-1.5 w-1.5 rounded-full bg-gold-400 shadow-sm shadow-gold-300" />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {/* Bottom workspace status */}
        <div className="border-t border-gold-500/20 p-4">
          <div className="rounded-xl border border-gold-500/25 bg-black/40 p-3.5">
            <div className="flex items-center justify-between">
              <span className="font-bodoni-bold text-sm text-gold-300">
                Atelier Edition
              </span>
              <span className="rounded-full bg-gold-500/20 px-2 py-0.5 text-[10px] font-semibold text-gold-300">
                UI Ready
              </span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-zinc-400">
              Frontend workspace active. Ready to connect Groq, RAG &amp; Stable Diffusion APIs.
            </p>
          </div>
        </div>
      </aside>
    </>
  )
}
