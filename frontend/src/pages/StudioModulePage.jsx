import { Link } from 'react-router-dom'
import { ArrowLeft, Layers } from 'lucide-react'

/**
 * Clean frontend workspace shell for individual BrandCraft modules before backend integration.
 */
export default function StudioModulePage({
  title,
  cursiveSubtitle,
  description,
  plannedEndpoints,
  highlights,
  icon: Icon,
}) {
  return (
    <div className="space-y-6">
      <div className="rounded-3xl border border-burgundy-200/80 bg-white p-6 shadow-xs sm:p-8">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-4">
            <div className="flex h-13 w-13 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-burgundy-800 to-zinc-950 text-gold-400 shadow-md">
              <Icon className="h-6 w-6" />
            </div>
            <div>
              <div className="flex flex-wrap items-baseline gap-2">
                <h2 className="font-bodoni-bold text-2xl text-zinc-950 sm:text-3xl">
                  {title}
                </h2>
                <span className="font-brand-cursive text-3xl text-burgundy-700">
                  {cursiveSubtitle}
                </span>
              </div>
              <p className="mt-1.5 max-w-2xl text-sm text-zinc-600">{description}</p>
            </div>
          </div>

          <Link
            to="/"
            className="inline-flex w-fit items-center gap-2 rounded-xl border border-zinc-200 bg-zinc-50 px-4 py-2 text-xs font-semibold text-zinc-800 transition hover:border-burgundy-300 hover:bg-burgundy-50 hover:text-burgundy-800"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Dashboard
          </Link>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-3">
          {highlights.map((item) => (
            <div
              key={item.label}
              className="rounded-2xl border border-zinc-200/80 bg-[#fcfafb] p-4"
            >
              <p className="font-bodoni-bold text-base text-burgundy-800">
                {item.label}
              </p>
              <p className="mt-1 text-xs leading-relaxed text-zinc-600">{item.detail}</p>
            </div>
          ))}
        </div>

        <div className="mt-6 flex flex-col justify-between gap-3 rounded-2xl border border-gold-300/70 bg-gradient-to-r from-gold-100/60 via-burgundy-50/60 to-white p-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2.5 text-xs text-zinc-700">
            <Layers className="h-4 w-4 shrink-0 text-burgundy-700" />
            <span>
              <strong>Frontend Ready:</strong> Service stub prepared in{' '}
              <code className="rounded bg-white px-1.5 py-0.5 text-burgundy-800">
                src/services/brandService.js
              </code>{' '}
              ({plannedEndpoints}).
            </span>
          </div>
          <span className="w-fit rounded-full bg-zinc-950 px-3 py-1 text-[11px] font-semibold text-gold-300">
            Backend Pending
          </span>
        </div>
      </div>
    </div>
  )
}
