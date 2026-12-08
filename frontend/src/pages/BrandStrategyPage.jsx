import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { ShieldCheck, TrendingUp, Swords, Loader2, AlertCircle } from 'lucide-react'
import {
  generateGrowthAdvice,
  getApiErrorMessage,
  listProjects,
  runCompetitorAnalysis,
  runConsistencyCheck,
} from '../services/api'

export default function BrandStrategyPage() {
  const [tab, setTab] = useState('competitor') // 'competitor' | 'consistency' | 'growth'
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Competitor form
  const [competitorsText, setCompetitorsText] = useState('')
  const [compResult, setCompResult] = useState(null)

  // Consistency form
  const [assetCopy, setAssetCopy] = useState('')
  const [brandVoice, setBrandVoice] = useState('Refined, luxury, and confident')
  const [targetColors, setTargetColors] = useState('Burgundy, Gold, and Black')
  const [targetFonts, setTargetFonts] = useState('Bodoni MT Bold and Cursive')
  const [checkResult, setCheckResult] = useState(null)

  // Growth form
  const [businessStage, setBusinessStage] = useState('Early Startup')
  const [targetAudience, setTargetAudience] = useState('')
  const [challenges, setChallenges] = useState('')
  const [growthResult, setGrowthResult] = useState(null)

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (!active) return
        setProjects(data)
        if (data.length > 0) {
          setSelectedProjectId(String(data[0].id))
          setTargetAudience(data[0].target_audience)
        }
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  const handleCompetitorSubmit = async (e) => {
    e.preventDefault()
    const names = competitorsText
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const [competitor_name, website_url] = line.split('|').map((s) => s.trim())
        return { competitor_name, website_url: website_url || null }
      })

    if (!selectedProjectId || names.length === 0) {
      toast.error('Select a project and enter at least one competitor.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await runCompetitorAnalysis({
        project_id: Number(selectedProjectId),
        competitors: names,
      })
      setCompResult(res)
      toast.success('Competitor analysis completed & saved!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handleConsistencySubmit = async (e) => {
    e.preventDefault()
    if (!selectedProjectId || assetCopy.trim().length < 10) {
      toast.error('Select a project and enter at least 10 characters of copy/description.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await runConsistencyCheck({
        project_id: Number(selectedProjectId),
        content_or_asset_description: assetCopy.trim(),
        brand_voice: brandVoice,
        target_colors: targetColors,
        target_fonts: targetFonts,
      })
      setCheckResult(res)
      toast.success('Consistency audit completed & saved!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handleGrowthSubmit = async (e) => {
    e.preventDefault()
    if (!selectedProjectId || targetAudience.trim().length < 2) {
      toast.error('Select a project and specify your target audience.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await generateGrowthAdvice({
        project_id: Number(selectedProjectId),
        business_stage: businessStage,
        target_audience: targetAudience.trim(),
        current_challenges: challenges.trim(),
      })
      setGrowthResult(res)
      toast.success('Growth roadmap generated & saved!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 rounded-3xl border border-burgundy-200/80 bg-white p-4 shadow-xs sm:flex-row sm:items-center">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setTab('competitor')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'competitor'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <Swords className="h-4 w-4 text-gold-400" />
            Competitor Analysis
          </button>
          <button
            type="button"
            onClick={() => {
              setTab('consistency')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'consistency'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <ShieldCheck className="h-4 w-4 text-gold-400" />
            Consistency Checker
          </button>
          <button
            type="button"
            onClick={() => {
              setTab('growth')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'growth'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <TrendingUp className="h-4 w-4 text-gold-400" />
            Growth Advisor
          </button>
        </div>

        <select
          value={selectedProjectId}
          onChange={(e) => setSelectedProjectId(e.target.value)}
          className="rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs font-medium outline-none focus:border-burgundy-600"
        >
          {projects.length === 0 && <option value="">No projects available</option>}
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.project_name} ({p.business_name})
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-2xl border border-burgundy-200 bg-burgundy-50 px-4 py-3 text-xs text-burgundy-900">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
          <span>{error}</span>
        </div>
      )}

      {tab === 'competitor' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleCompetitorSubmit}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">AI Competitor Analysis</h2>
            <p className="text-xs text-zinc-500">
              Enter one competitor per line (optionally add URL after <code>|</code>).
            </p>
            <textarea
              rows={5}
              required
              value={competitorsText}
              onChange={(e) => setCompetitorsText(e.target.value)}
              placeholder={'Aesop | https://aesop.com\nLa Mer | https://cremedelamer.com'}
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
            <button
              type="submit"
              disabled={loading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Analyze Competitors
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Competitive Intelligence</h3>
            {!compResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Submit competitors to compare positioning, strengths, and weaknesses.
              </p>
            )}
            {compResult && !loading && (
              <div className="space-y-4 text-xs">
                <p className="rounded-2xl border border-burgundy-200 bg-burgundy-50/40 p-4 text-zinc-800">
                  <strong>Summary:</strong> {compResult.analysis_summary}
                </p>
                {compResult.items?.map((item, idx) => (
                  <div key={idx} className="rounded-2xl border border-zinc-200 bg-[#fcfafb] p-4">
                    <p className="font-bodoni-bold text-base text-zinc-950">
                      {item.competitor_name}
                    </p>
                    <p className="mt-1 text-emerald-800">
                      <strong>Strengths:</strong> {item.strengths?.join(' · ')}
                    </p>
                    <p className="mt-1 text-burgundy-800">
                      <strong>Weaknesses:</strong> {item.weaknesses?.join(' · ')}
                    </p>
                    <p className="mt-1 text-zinc-700">
                      <strong>Strategy:</strong> {item.branding_strategy}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'consistency' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleConsistencySubmit}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">Brand Consistency Checker</h2>
            <textarea
              rows={4}
              required
              value={assetCopy}
              onChange={(e) => setAssetCopy(e.target.value)}
              placeholder="Paste campaign copy, website text, or describe a visual asset to audit..."
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
            <input
              type="text"
              value={brandVoice}
              onChange={(e) => setBrandVoice(e.target.value)}
              placeholder="Target Brand Voice"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600"
            />
            <input
              type="text"
              value={targetColors}
              onChange={(e) => setTargetColors(e.target.value)}
              placeholder="Target Colors"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600"
            />
            <input
              type="text"
              value={targetFonts}
              onChange={(e) => setTargetFonts(e.target.value)}
              placeholder="Target Fonts"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600"
            />
            <button
              type="submit"
              disabled={loading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Run Consistency Audit
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Compliance Report</h3>
            {!checkResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Submit copy or design details to score alignment with your brand guidelines.
              </p>
            )}
            {checkResult && !loading && (
              <div className="space-y-4 text-xs">
                <div className="flex items-center justify-between rounded-2xl border border-gold-300 bg-gold-100/40 p-4">
                  <span className="font-bodoni-bold text-lg text-zinc-950">Consistency Score</span>
                  <span className="font-bodoni-bold text-3xl text-burgundy-800">
                    {Math.round(checkResult.consistency_score)}/100
                  </span>
                </div>
                <p className="text-zinc-700">{checkResult.overall_feedback}</p>
                {checkResult.findings?.map((f, idx) => (
                  <div key={idx} className="rounded-xl border border-zinc-200 p-3.5">
                    <span className="font-semibold text-burgundy-800 uppercase">
                      {f.category} ({f.severity})
                    </span>
                    <p className="mt-1 text-zinc-800">{f.description}</p>
                    <p className="mt-1 text-emerald-800">
                      <strong>Fix:</strong> {f.suggestion}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'growth' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleGrowthSubmit}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">Brand Growth Advisor</h2>
            <select
              value={businessStage}
              onChange={(e) => setBusinessStage(e.target.value)}
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600"
            >
              <option value="Idea / Pre-Launch">Idea / Pre-Launch</option>
              <option value="Early Startup">Early Startup</option>
              <option value="Growth Stage">Growth Stage</option>
              <option value="Scaling Enterprise">Scaling Enterprise</option>
            </select>
            <input
              type="text"
              required
              value={targetAudience}
              onChange={(e) => setTargetAudience(e.target.value)}
              placeholder="Target Audience"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600"
            />
            <textarea
              rows={3}
              value={challenges}
              onChange={(e) => setChallenges(e.target.value)}
              placeholder="Current growth challenges (e.g., low Instagram conversion, retention)..."
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 text-sm outline-none focus:border-burgundy-600"
            />
            <button
              type="submit"
              disabled={loading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Generate Growth Roadmap
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Strategic Recommendations</h3>
            {!growthResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Enter your business stage and challenges to receive prioritized growth actions.
              </p>
            )}
            {growthResult && !loading && (
              <div className="space-y-3 text-xs">
                <p className="rounded-2xl border border-burgundy-200 bg-burgundy-50/40 p-4 text-zinc-800">
                  {growthResult.strategic_overview}
                </p>
                {growthResult.recommendations?.map((rec) => (
                  <div
                    key={rec.recommendation_id}
                    className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3.5"
                  >
                    <span className="rounded-full bg-gold-100 px-2.5 py-0.5 font-semibold text-zinc-900 uppercase">
                      {rec.priority} priority
                    </span>
                    <p className="mt-2 text-sm text-zinc-800">{rec.recommendation}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
