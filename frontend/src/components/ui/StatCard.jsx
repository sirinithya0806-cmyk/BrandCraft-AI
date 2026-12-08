/**
 * Reusable KPI stat card for the BrandCraft dashboard.
 */
export default function StatCard({ title, value, delta, icon: Icon, accentClass }) {
  return (
    <div className="group relative overflow-hidden rounded-2xl border border-zinc-200/80 bg-white p-5 shadow-xs transition duration-200 hover:-translate-y-0.5 hover:border-gold-400/70 hover:shadow-lg hover:shadow-burgundy-900/5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold tracking-wider text-zinc-500 uppercase">
            {title}
          </p>
          <p className="mt-2 font-bodoni-bold text-3xl text-zinc-950">
            {value}
          </p>
        </div>

        <div
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl shadow-sm ${accentClass}`}
        >
          <Icon className="h-5 w-5" />
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-zinc-100 pt-3">
        <span className="text-xs font-medium text-burgundy-700">{delta}</span>
        <span className="h-1.5 w-8 rounded-full bg-gradient-to-r from-burgundy-700 to-gold-400 opacity-75 transition group-hover:w-12" />
      </div>
    </div>
  )
}
