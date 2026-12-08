import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Sparkles,
  PenTool,
  Image,
  Bot,
  FolderKanban,
  Download,
  Layers,
  Palette,
  FileText,
  ArrowRight,
  Crown,
  Loader2,
  BookOpen,
  Megaphone,
  Swords,
  Languages,
  Activity,
} from 'lucide-react'
import { StatCard, ModuleCard } from '../components'
import { getApiErrorMessage, getDashboardStats } from '../services/api'

const modules = [
  {
    title: 'Brand Identity',
    cursiveTag: 'Signature',
    description:
      'Generate memorable brand names, taglines, slogans, and authentic mission & vision statements tailored to your niche.',
    features: ['Brand Names', 'Slogans & Taglines', 'Mission & Vision'],
    to: '/identity',
    icon: Sparkles,
    badgeClass: 'bg-gradient-to-br from-burgundy-700 to-zinc-950 text-gold-300',
    borderAccent: 'border-burgundy-200/80 hover:border-gold-400',
  },
  {
    title: 'Content Studio',
    cursiveTag: 'Editorial',
    description:
      'Craft high-converting Instagram captions, product descriptions, curated hashtags, and persuasive advertisement copy.',
    features: ['Instagram Posts', 'Product Copy', 'Hashtags & Ads'],
    to: '/content',
    icon: PenTool,
    badgeClass: 'bg-gradient-to-br from-amber-500 to-burgundy-700 text-white',
    borderAccent: 'border-amber-200/80 hover:border-gold-500',
  },
  {
    title: 'Visual Studio',
    cursiveTag: 'Atelier',
    description:
      'Design logos, promotional posters, and social media visuals in Modern, Luxury, Minimalistic, Vintage, or Creative styles.',
    features: ['Logo Design', 'Promo Posters', '6 Style Presets'],
    to: '/visuals',
    icon: Image,
    badgeClass: 'bg-gradient-to-br from-zinc-950 to-purple-900 text-gold-300',
    borderAccent: 'border-purple-200/80 hover:border-purple-400',
  },
  {
    title: 'AI Chatbot',
    cursiveTag: 'Oracle',
    description:
      'Ask branding strategy, logo concept, and marketing questions grounded in your active project profile and guidelines.',
    features: ['Project Context', 'RAG Grounded', 'Chat History'],
    to: '/assistant',
    icon: Bot,
    badgeClass: 'bg-gradient-to-br from-emerald-700 to-zinc-900 text-gold-200',
    borderAccent: 'border-emerald-200/80 hover:border-emerald-400',
  },
  {
    title: 'Knowledge Base',
    cursiveTag: 'Archive',
    description:
      'Upload PDF, TXT, and DOCX brand guidelines to ChromaDB and ask RAG-powered questions scoped to each project.',
    features: ['PDF/TXT/DOCX', 'ChromaDB RAG', 'Project Scoped'],
    to: '/knowledge-base',
    icon: BookOpen,
    badgeClass: 'bg-gradient-to-br from-indigo-800 to-zinc-950 text-gold-300',
    borderAccent: 'border-indigo-200/80 hover:border-indigo-400',
  },
  {
    title: 'Project Manager',
    cursiveTag: 'Portfolio',
    description:
      'Organize startup business profiles, revisit previous AI generations, and edit or delete branding projects anytime.',
    features: ['Business Profiles', 'Full History', 'CRUD Management'],
    to: '/projects',
    icon: FolderKanban,
    badgeClass: 'bg-gradient-to-br from-rose-700 to-burgundy-900 text-gold-200',
    borderAccent: 'border-rose-200/80 hover:border-rose-400',
  },
  {
    title: 'Package Export',
    cursiveTag: 'Dossier',
    description:
      'Compile business profile, brand identities, content, colors, and assets into a downloadable PDF or ZIP Brand Kit.',
    features: ['Complete PDF', 'Full ZIP Kit', 'Visual Assets'],
    to: '/exports',
    icon: Download,
    badgeClass: 'bg-gradient-to-br from-gold-500 to-amber-700 text-zinc-950',
    borderAccent: 'border-gold-300/80 hover:border-gold-500',
  },
  {
    title: 'Campaigns',
    cursiveTag: 'Launch',
    description:
      'Generate multi-channel marketing campaigns (Instagram, ads, email) in English, Telugu, or Hindi.',
    features: ['Multi-Channel', 'Hashtags', 'EN / TE / HI'],
    to: '/campaigns',
    icon: Megaphone,
    badgeClass: 'bg-gradient-to-br from-burgundy-700 to-amber-700 text-gold-200',
    borderAccent: 'border-burgundy-200/80 hover:border-gold-400',
  },
  {
    title: 'Moodboard & Packaging',
    cursiveTag: 'Craft',
    description:
      'Create curated moodboards, packaging designs, and SEO website copy backed by Groq and Stable Diffusion.',
    features: ['Moodboards', 'Packaging', 'Website Copy'],
    to: '/design-lab',
    icon: Palette,
    badgeClass: 'bg-gradient-to-br from-zinc-950 to-burgundy-800 text-gold-300',
    borderAccent: 'border-gold-300/80 hover:border-gold-500',
  },
  {
    title: 'Strategy & Insights',
    cursiveTag: 'Counsel',
    description:
      'Run AI competitor analysis, brand consistency checks, growth roadmaps, sentiment analysis & localization.',
    features: ['Competitors', 'Consistency', 'Sentiment & Growth'],
    to: '/strategy',
    icon: Swords,
    badgeClass: 'bg-gradient-to-br from-emerald-800 to-zinc-950 text-gold-300',
    borderAccent: 'border-emerald-200/80 hover:border-emerald-400',
  },
  {
    title: 'Sentiment & Languages',
    cursiveTag: 'Voices',
    description:
      'Analyze customer review sentiment and localize brand slogans or copy across English, Telugu, and Hindi.',
    features: ['Reviews NLP', 'Telugu (te)', 'Hindi (hi)'],
    to: '/insights',
    icon: Languages,
    badgeClass: 'bg-gradient-to-br from-purple-800 to-burgundy-900 text-gold-200',
    borderAccent: 'border-purple-200/80 hover:border-purple-400',
  },
]

const stylePresets = [
  { name: 'Modern', dot: 'bg-purple-600' },
  { name: 'Minimalistic', dot: 'bg-zinc-900' },
  { name: 'Luxury', dot: 'bg-gold-500' },
  { name: 'Vintage', dot: 'bg-burgundy-700' },
  { name: 'Professional', dot: 'bg-sky-600' },
  { name: 'Creative', dot: 'bg-rose-500' },
]

export default function Dashboard() {
  const [dashboardState, setDashboardState] = useState({
    loading: true,
    error: '',
    stats: null,
  })

  useEffect(() => {
    let active = true
    getDashboardStats()
      .then((statsData) => {
        if (active) {
          setDashboardState({ loading: false, error: '', stats: statsData })
        }
      })
      .catch((err) => {
        if (active) {
          setDashboardState({ loading: false, error: getApiErrorMessage(err), stats: null })
        }
      })
    return () => {
      active = false
    }
  }, [])

  const liveStats = dashboardState.stats
  const statCards = [
    {
      title: 'Total Brands Created',
      value: dashboardState.loading
        ? '—'
        : String(liveStats?.total_projects ?? liveStats?.total_brands ?? 0),
      delta: `${liveStats?.total_brand_identities ?? 0} saved brand identities`,
      icon: FolderKanban,
      accentClass: 'bg-burgundy-700 text-gold-300',
    },
    {
      title: 'Visual Assets',
      value: dashboardState.loading ? '—' : String(liveStats?.total_generated_assets ?? 0),
      delta: 'Logos, posters, banners & packaging',
      icon: Image,
      accentClass: 'bg-zinc-950 text-gold-400',
    },
    {
      title: 'Content Generated',
      value: dashboardState.loading ? '—' : String(liveStats?.total_generated_contents ?? 0),
      delta: 'Captions, ads & descriptions',
      icon: PenTool,
      accentClass: 'bg-amber-500/20 text-amber-800 border border-amber-300',
    },
    {
      title: 'Active Campaigns',
      value: dashboardState.loading ? '—' : String(liveStats?.active_campaigns ?? 0),
      delta: 'Saved multi-channel campaigns',
      icon: Megaphone,
      accentClass: 'bg-purple-100 text-purple-800 border border-purple-200',
    },
  ]

  const recentProjects = liveStats?.recent_projects ?? []
  const recentActivities = liveStats?.recent_activities ?? []

  return (
    <div className="space-y-8">
      {/* Hero Banner */}
      <section className="relative overflow-hidden rounded-3xl border border-gold-500/35 bg-gradient-to-br from-[#0b0a0d] via-[#340917] to-[#68132d] p-6 text-white shadow-xl sm:p-8 lg:p-10">
        <div className="pointer-events-none absolute -top-24 -right-24 h-64 w-64 rounded-full bg-gold-500/15 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 left-1/3 h-56 w-56 rounded-full bg-purple-500/15 blur-3xl" />

        <div className="relative flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="max-w-2xl space-y-3">
            <div className="inline-flex items-center gap-2 rounded-full border border-gold-400/40 bg-black/40 px-3.5 py-1 text-xs font-semibold text-gold-300">
              <Crown className="h-3.5 w-3.5 text-gold-400" />
              Generative AI–Powered Branding Automation
            </div>

            <h2 className="font-bodoni-bold text-3xl leading-tight text-white sm:text-4xl">
              Craft Iconic Brands with{' '}
              <span className="font-brand-cursive text-4xl text-gold-300 sm:text-5xl">
                Timeless Precision
              </span>
            </h2>

            <p className="text-sm leading-relaxed text-zinc-200/90 sm:text-base">
              Unite AI brand identity, editorial copywriting, Stable Diffusion visual assets, and
              RAG-grounded guidelines in one refined creative studio built for startups and creators.
            </p>

            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to="/identity"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-gold-400 to-gold-500 px-5 py-2.5 text-sm font-bold text-zinc-950 shadow-lg shadow-gold-500/20 transition hover:brightness-105"
              >
                <Sparkles className="h-4 w-4" />
                Launch Identity Studio
              </Link>
              <Link
                to="/visuals"
                className="inline-flex items-center gap-2 rounded-xl border border-gold-400/40 bg-white/10 px-5 py-2.5 text-sm font-semibold text-white backdrop-blur-xs transition hover:bg-white/15"
              >
                <Palette className="h-4 w-4 text-gold-300" />
                Explore Visual Styles
              </Link>
            </div>
          </div>

          {/* Right side summary panel */}
          <div className="w-full rounded-2xl border border-gold-400/25 bg-black/45 p-5 backdrop-blur-md lg:w-80">
            <div className="flex items-center justify-between border-b border-white/10 pb-3">
              <span className="font-bodoni-bold text-base text-gold-300">
                Brand Style Presets
              </span>
              <Layers className="h-4 w-4 text-gold-400" />
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2">
              {stylePresets.map((preset) => (
                <div
                  key={preset.name}
                  className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs text-zinc-200"
                >
                  <span className={`h-2 w-2 rounded-full ${preset.dot}`} />
                  <span>{preset.name}</span>
                </div>
              ))}
            </div>
            <p className="mt-3 text-[11px] text-zinc-400">
              Select a preset inside Identity Studio or Visual Studio to shape every brand asset.
            </p>
          </div>
        </div>
      </section>

      {/* Live Business KPI Metrics */}
      <section aria-label="Dashboard metrics">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {statCards.map((item) => (
            <StatCard key={item.title} {...item} />
          ))}
        </div>
      </section>

      {/* Core AI Modules Grid */}
      <section className="space-y-4">
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-semibold tracking-widest text-burgundy-700 uppercase">
              Integrated AI Workflow
            </p>
            <h2 className="font-bodoni-bold text-2xl text-zinc-950 sm:text-3xl">
              Branding Automation{' '}
              <span className="font-brand-cursive text-3xl text-burgundy-700">
                Modules
              </span>
            </h2>
          </div>
          <Link
            to="/projects"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-burgundy-700 transition hover:text-burgundy-900"
          >
            View all brand projects
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {modules.map((mod) => (
            <ModuleCard key={mod.title} {...mod} />
          ))}
        </div>
      </section>

      {/* Real Recent Brand Projects + Palette Showcase */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-zinc-200/80 bg-white p-6 shadow-xs lg:col-span-2">
          <div className="flex items-center justify-between border-b border-zinc-100 pb-4">
            <div>
              <h3 className="font-bodoni-bold text-xl text-zinc-950">
                Recent Brand Projects
              </h3>
              <p className="text-xs text-zinc-500">
                Your latest brand workspaces and active reputation status
              </p>
            </div>
            <Link
              to="/projects"
              className="rounded-lg border border-burgundy-200 bg-burgundy-50 px-3 py-1.5 text-xs font-semibold text-burgundy-800 transition hover:bg-burgundy-100"
            >
              Manage
            </Link>
          </div>

          {dashboardState.loading ? (
            <div className="flex items-center justify-center gap-2 py-10 text-sm text-zinc-500">
              <Loader2 className="h-4 w-4 animate-spin text-burgundy-700" />
              Loading recent projects from database...
            </div>
          ) : dashboardState.error ? (
            <div className="mt-4 rounded-xl border border-burgundy-200 bg-burgundy-50/70 p-4 text-xs text-burgundy-800">
              Could not load projects: {dashboardState.error}
            </div>
          ) : recentProjects.length === 0 ? (
            <div className="py-10 text-center">
              <p className="font-bodoni-bold text-base text-zinc-800">
                No branding projects saved yet
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                Create your first business profile in Brand Projects to begin saving AI results.
              </p>
              <Link
                to="/projects"
                className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-4 py-2 text-xs font-semibold text-gold-200"
              >
                Create Project
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          ) : (
            <div className="mt-4 divide-y divide-zinc-100">
              {recentProjects.map((project) => (
                <div
                  key={project.id}
                  className="flex flex-col justify-between gap-3 py-3.5 sm:flex-row sm:items-center"
                >
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-burgundy-800 to-zinc-950 font-bodoni-bold text-sm text-gold-300">
                      {project.business_name.charAt(0).toUpperCase()}
                    </div>
                    <div>
                      <p className="font-bodoni-bold text-base text-zinc-900">
                        {project.business_name}
                      </p>
                      <p className="text-xs text-zinc-500">
                        {project.project_name} · {project.industry}
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {project.reputation_status && (
                      <span className="inline-flex w-fit items-center rounded-full border border-gold-300 bg-gold-50 px-2.5 py-0.5 text-[11px] font-semibold text-zinc-800">
                        {project.reputation_status}
                      </span>
                    )}
                    <span className="inline-flex w-fit items-center rounded-full border border-burgundy-200 bg-burgundy-50 px-3 py-1 text-xs font-medium text-burgundy-800">
                      {project.brand_style}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {recentActivities.length > 0 && (
            <div className="mt-6 border-t border-zinc-100 pt-5">
              <div className="mb-3 flex items-center gap-2">
                <Activity className="h-4 w-4 text-burgundy-700" />
                <h4 className="font-bodoni-bold text-base text-zinc-900">Recent Activities</h4>
              </div>
              <div className="space-y-2">
                {recentActivities.map((act, idx) => (
                  <div
                    key={`${act.activity_type}-${idx}`}
                    className="flex items-center justify-between gap-3 rounded-xl border border-zinc-100 bg-zinc-50/70 px-3.5 py-2.5 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-zinc-800">{act.title}</p>
                      <p className="truncate text-zinc-500">{act.detail}</p>
                    </div>
                    <span className="shrink-0 text-[11px] text-zinc-400">
                      {new Date(act.timestamp).toLocaleDateString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Luxury Brand Signature Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-gold-400/40 bg-gradient-to-b from-zinc-950 via-[#2a0712] to-burgundy-900 p-6 text-white shadow-lg">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold tracking-widest text-gold-300 uppercase">
                Signature Palette
              </span>
              <FileText className="h-4 w-4 text-gold-400" />
            </div>

            <h3 className="mt-3 font-bodoni-bold text-2xl text-white">
              Burgundy, Gold &amp;{' '}
              <span className="font-brand-cursive text-3xl text-gold-300">
                Obsidian
              </span>
            </h3>
            <p className="mt-2 text-xs leading-relaxed text-zinc-300">
              Paired with bold Bodoni MT display headings and expressive script accents for an
              editorial luxury SaaS aesthetic.
            </p>

            <div className="mt-5 grid grid-cols-3 gap-2.5">
              <div className="rounded-xl border border-white/10 bg-[#731430] p-3 text-center">
                <span className="block text-[11px] font-semibold text-gold-200">Burgundy</span>
                <span className="text-[10px] text-white/70">#731430</span>
              </div>
              <div className="rounded-xl border border-white/10 bg-[#d4af37] p-3 text-center">
                <span className="block text-[11px] font-semibold text-zinc-950">Gold</span>
                <span className="text-[10px] text-zinc-900/80">#D4AF37</span>
              </div>
              <div className="rounded-xl border border-white/15 bg-[#0b0a0d] p-3 text-center">
                <span className="block text-[11px] font-semibold text-white">Black</span>
                <span className="text-[10px] text-zinc-400">#0B0A0D</span>
              </div>
            </div>
          </div>

          <Link
            to="/exports"
            className="mt-6 inline-flex items-center justify-center gap-2 rounded-xl border border-gold-400/50 bg-gold-500/15 px-4 py-2.5 text-xs font-semibold text-gold-200 transition hover:bg-gold-500/25"
          >
            <Download className="h-4 w-4 text-gold-400" />
            Export PDF Brand Package
          </Link>
        </div>
      </section>
    </div>
  )
}
