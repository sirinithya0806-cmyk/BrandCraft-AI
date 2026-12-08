import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { MessageSquareHeart, Languages, Loader2, AlertCircle } from 'lucide-react'
import {
  analyzeSentiment,
  getApiErrorMessage,
  listProjects,
  runMultilingualAssistant,
} from '../services/api'

export default function InsightsMultilingualPage() {
  const [tab, setTab] = useState('sentiment') // 'sentiment' | 'multilingual'
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Sentiment state
  const [reviewsInput, setReviewsInput] = useState('')
  const [sentimentResult, setSentimentResult] = useState(null)

  // Multilingual state
  const [sourceText, setSourceText] = useState('')
  const [targetLang, setTargetLang] = useState('te')
  const [contentGoal, setContentGoal] = useState('Brand slogan and social launch post')
  const [multiResult, setMultiResult] = useState(null)

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (!active) return
        setProjects(data)
        if (data.length > 0) setSelectedProjectId(String(data[0].id))
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  const handleSentimentSubmit = async (e) => {
    e.preventDefault()
    if (!selectedProjectId) {
      toast.error('Create or select a project first.')
      return
    }
    const parsedReviews = reviewsInput
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line, idx) => {
        const parts = line.split('|').map((p) => p.trim())
        if (parts.length >= 2) {
          return { customer_name: parts[0], review_text: parts[1], source: parts[2] || 'direct' }
        }
        return { customer_name: `Customer ${idx + 1}`, review_text: line, source: 'direct' }
      })

    if (parsedReviews.length === 0) {
      toast.error('Enter at least one customer review.')
      return
    }

    setLoading(true)
    setError('')
    try {
      const res = await analyzeSentiment({
        project_id: Number(selectedProjectId),
        reviews: parsedReviews,
      })
      setSentimentResult(res)
      toast.success('Sentiment analysis saved!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handleMultilingualSubmit = async (e) => {
    e.preventDefault()
    if (sourceText.trim().length < 3) {
      toast.error('Enter at least 3 characters of text or brief.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await runMultilingualAssistant({
        project_id: selectedProjectId ? Number(selectedProjectId) : null,
        source_text: sourceText.trim(),
        target_language: targetLang,
        content_goal: contentGoal.trim(),
      })
      setMultiResult(res)
      toast.success(`Generated ${res.language_label} branding copy!`)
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
              setTab('sentiment')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'sentiment'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <MessageSquareHeart className="h-4 w-4 text-gold-400" />
            Sentiment Analyzer
          </button>
          <button
            type="button"
            onClick={() => {
              setTab('multilingual')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'multilingual'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <Languages className="h-4 w-4 text-gold-400" />
            Multilingual Assistant (EN / TE / HI)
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

      {tab === 'sentiment' ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleSentimentSubmit}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">Customer Sentiment Analyzer</h2>
            <p className="text-xs text-zinc-500">
              Enter one review per line (optionally <code>Name | Review Text | Source</code>).
            </p>
            <textarea
              rows={6}
              required
              value={reviewsInput}
              onChange={(e) => setReviewsInput(e.target.value)}
              placeholder={
                'Ananya | The burgundy bottle feels ultra luxurious and absorbs fast! | Instagram\nRavi | Packaging arrived slightly dented though serum is good. | Website'
              }
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 text-sm outline-none focus:border-burgundy-600"
            />
            <button
              type="submit"
              disabled={loading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Analyze Customer Sentiment
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Sentiment Report</h3>
            {!sentimentResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Paste customer reviews on the left to classify sentiment and detect themes.
              </p>
            )}
            {sentimentResult && !loading && (
              <div className="space-y-4 text-xs">
                <div className="grid grid-cols-3 gap-3 text-center">
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3">
                    <p className="font-semibold text-emerald-800">Positive</p>
                    <p className="font-bodoni-bold text-2xl text-emerald-900">
                      {sentimentResult.positive_count}
                    </p>
                  </div>
                  <div className="rounded-xl border border-zinc-200 bg-zinc-50 p-3">
                    <p className="font-semibold text-zinc-700">Neutral</p>
                    <p className="font-bodoni-bold text-2xl text-zinc-900">
                      {sentimentResult.neutral_count}
                    </p>
                  </div>
                  <div className="rounded-xl border border-burgundy-200 bg-burgundy-50 p-3">
                    <p className="font-semibold text-burgundy-800">Negative</p>
                    <p className="font-bodoni-bold text-2xl text-burgundy-900">
                      {sentimentResult.negative_count}
                    </p>
                  </div>
                </div>
                <p className="rounded-2xl border border-zinc-200 bg-[#fcfafb] p-3.5 text-zinc-800">
                  <strong>Summary:</strong> {sentimentResult.overall_summary}
                </p>
                {sentimentResult.results?.map((r, idx) => (
                  <div key={idx} className="rounded-xl border border-zinc-200 p-3.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-zinc-900">{r.customer_name}</span>
                      <span className="rounded-full bg-gold-100 px-2.5 py-0.5 font-semibold text-zinc-900 uppercase">
                        {r.sentiment} ({Math.round((r.confidence_score || 0) * 100)}%)
                      </span>
                    </div>
                    <p className="mt-1 text-zinc-700">{r.review_text}</p>
                    {r.detected_themes?.length > 0 && (
                      <p className="mt-1 text-burgundy-700">
                        Themes: {r.detected_themes.join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleMultilingualSubmit}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">
              Multilingual Branding Assistant
            </h2>
            <select
              value={targetLang}
              onChange={(e) => setTargetLang(e.target.value)}
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600"
            >
              <option value="en">English (en)</option>
              <option value="te">Telugu (te)</option>
              <option value="hi">Hindi (hi)</option>
            </select>
            <input
              type="text"
              value={contentGoal}
              onChange={(e) => setContentGoal(e.target.value)}
              placeholder="Content Goal"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600"
            />
            <textarea
              rows={4}
              required
              value={sourceText}
              onChange={(e) => setSourceText(e.target.value)}
              placeholder="Enter brand brief, slogan, or copy to localize into English, Telugu, or Hindi..."
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 text-sm outline-none focus:border-burgundy-600"
            />
            <button
              type="submit"
              disabled={loading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Generate Multilingual Copy
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Localized Branding Output</h3>
            {!multiResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Supports English (en), Telugu (te), and Hindi (hi) via Groq Cloud.
              </p>
            )}
            {multiResult && !loading && (
              <div className="space-y-4 text-xs">
                <div className="rounded-2xl border border-burgundy-200 bg-burgundy-50/40 p-4">
                  <p className="font-semibold text-burgundy-800 uppercase">
                    {multiResult.language_label} Adaptation
                  </p>
                  <p className="mt-2 whitespace-pre-wrap text-sm text-zinc-900">
                    {multiResult.adapted_text}
                  </p>
                </div>
                {multiResult.tagline_variants?.length > 0 && (
                  <div className="rounded-2xl border border-zinc-200 p-4">
                    <p className="font-semibold text-zinc-900">Tagline Variants</p>
                    <ul className="mt-1.5 space-y-1 text-sm text-zinc-800">
                      {multiResult.tagline_variants.map((t, i) => (
                        <li key={i}>• {t}</li>
                      ))}
                    </ul>
                  </div>
                )}
                <p className="text-zinc-600">
                  <strong>Cultural Notes:</strong> {multiResult.cultural_notes}
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
