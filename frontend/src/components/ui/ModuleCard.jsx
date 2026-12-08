import { Link } from 'react-router-dom'
import { ArrowUpRight } from 'lucide-react'

/**
 * Reusable interactive card representing a BrandCraft AI automation module.
 */
export default function ModuleCard({
  title,
  cursiveTag,
  description,
  features,
  to,
  icon: Icon,
  badgeClass,
  borderAccent,
}) {
  return (
    <Link
      to={to}
      className={`group flex flex-col justify-between rounded-2xl border bg-white p-6 shadow-xs transition duration-200 hover:-translate-y-1 hover:shadow-xl hover:shadow-burgundy-950/10 ${borderAccent}`}
    >
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className={`flex h-12 w-12 items-center justify-center rounded-xl ${badgeClass}`}>
            <Icon className="h-6 w-6" />
          </div>
          <span className="inline-flex items-center gap-1 rounded-full border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-[11px] font-semibold text-zinc-700 transition group-hover:border-gold-400 group-hover:bg-gold-100/50 group-hover:text-burgundy-800">
            Open
            <ArrowUpRight className="h-3.5 w-3.5" />
          </span>
        </div>

        <div className="mt-4 flex flex-wrap items-baseline gap-2">
          <h3 className="font-bodoni-bold text-xl text-zinc-950">{title}</h3>
          <span className="font-brand-cursive text-2xl text-burgundy-700">
            {cursiveTag}
          </span>
        </div>

        <p className="mt-2 text-sm leading-relaxed text-zinc-600">{description}</p>
      </div>

      <div className="mt-5 flex flex-wrap gap-1.5 border-t border-zinc-100 pt-4">
        {features.map((feat) => (
          <span
            key={feat}
            className="rounded-lg bg-burgundy-50 px-2.5 py-1 text-[11px] font-medium text-burgundy-800"
          >
            {feat}
          </span>
        ))}
      </div>
    </Link>
  )
}
