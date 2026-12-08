import { Menu, Plus, Sparkles, LogOut } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

/**
 * Reusable top navigation bar with responsive menu trigger, user profile, and logout.
 */
export default function Navbar({ title, subtitle, onOpenSidebar }) {
  const navigate = useNavigate()
  const { user, logout } = useAuth()

  const initials = (user?.name || 'BC')
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="sticky top-0 z-30 border-b border-burgundy-200/70 bg-white/90 backdrop-blur-md">
      <div className="flex h-16 items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        {/* Left: mobile menu + dynamic page heading */}
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            onClick={onOpenSidebar}
            className="inline-flex items-center justify-center rounded-xl border border-burgundy-200 bg-white p-2 text-burgundy-800 shadow-xs transition hover:bg-burgundy-50 lg:hidden"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="min-w-0">
            <div className="flex items-baseline gap-2">
              <h1 className="truncate font-bodoni-bold text-xl text-zinc-950 sm:text-2xl">
                {title}
              </h1>
              {subtitle && (
                <span className="hidden font-brand-cursive text-xl text-burgundy-700 sm:inline">
                  {subtitle}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Right: quick CTA + authenticated user + logout */}
        <div className="flex items-center gap-2.5 sm:gap-3">
          <button
            type="button"
            onClick={() => navigate('/identity')}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 via-burgundy-700 to-zinc-950 px-3.5 py-2 text-xs font-semibold text-gold-200 shadow-md shadow-burgundy-900/20 transition hover:brightness-110 sm:text-sm"
          >
            <Plus className="h-4 w-4 text-gold-400" />
            <span className="hidden sm:inline">New Brand</span>
            <Sparkles className="h-3.5 w-3.5 text-gold-400 sm:hidden" />
          </button>

          <div className="hidden items-center gap-2.5 border-l border-zinc-200 pl-3 sm:flex">
            <div className="flex h-9 w-9 items-center justify-center rounded-full border border-gold-400/60 bg-gradient-to-br from-burgundy-700 to-zinc-950 font-bodoni-bold text-sm text-gold-300">
              {initials}
            </div>
            <div className="hidden text-left xl:block">
              <p className="text-xs font-semibold text-zinc-900">{user?.name || 'Brand Studio'}</p>
              <p className="text-[11px] text-burgundy-700">{user?.email || 'Creator Workspace'}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            title="Logout"
            className="inline-flex items-center gap-1.5 rounded-xl border border-burgundy-200 bg-white px-3 py-2 text-xs font-semibold text-burgundy-800 transition hover:bg-burgundy-50"
          >
            <LogOut className="h-4 w-4" />
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      </div>
    </header>
  )
}
