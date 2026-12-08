import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import {
  PenTool,
  Copy,
  Check,
  Save,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Sparkles,
} from 'lucide-react'
import {
  assignContentToProject,
  generateMarketingContent,
  getApiErrorMessage,
  listProjects,
} from '../services/api'

const CONTENT_TYPES = [
  'Instagram captions',
  'Instagram post content',
  'Product descriptions',
  'Hashtag suggestions',
  'Advertisement copywriting',
  'Social media marketing content',
]

const TONES = [
  'Professional',
  'Friendly',
  'Luxury',
  'Creative',
  'Minimalistic',
  'Vintage',
  'Persuasive',
]

export default function ContentStudioPage() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [form, setForm] = useState({
    content_type: CONTENT_TYPES[0],
    product_or_business_description: '',
    target_audience: '',
    tone: 'Luxury',
    keywordsInput: '',
    language: 'English',
  })

  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (active) setProjects(data)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  const handleProjectSelect = (projectId) => {
    setSelectedProjectId(projectId)
    const found = projects.find((p) => String(p.id) === String(projectId))
    if (found) {
      setForm((prev) => ({
        ...prev,
        product_or_business_description: found.business_description,
        target_audience: found.target_audience,
      }))
    }
  }

  const handleGenerate = async (e) => {
    e.preventDefault()
    if (form.product_or_business_description.trim().length < 10) {
      const msg = 'Product or business description must be at least 10 characters.'
      setError(msg)
      toast.error(msg)
      return
    }
    if (form.target_audience.trim().length < 2) {
      const msg = 'Target audience must be at least 2 characters.'
      setError(msg)
      toast.error(msg)
      return
    }

    const keywords = form.keywordsInput
      .split(',')
      .map((k) => k.trim())
      .filter(Boolean)

    setLoading(true)
    setError('')
    setCopied(false)

    try {
      const payload = {
        project_id: selectedProjectId ? Number(selectedProjectId) : null,
        content_type: form.content_type,
        product_or_business_description: form.product_or_business_description.trim(),
        target_audience: form.target_audience.trim(),
        tone: form.tone,
        keywords,
        language: form.language.trim() || 'English',
      }
      const data = await generateMarketingContent(payload)
      setResult(data)
      toast.success(
        payload.project_id
          ? 'Content generated and saved to project!'
          : 'Marketing content generated!',
      )
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handleCopy = async () => {
    if (!result) return
    const textToCopy = [
      result.generated_text,
      result.call_to_action ? `\nCTA: ${result.call_to_action}` : '',
      result.hashtags?.length ? `\n${result.hashtags.join(' ')}` : '',
    ]
      .filter(Boolean)
      .join('\n')

    try {
      await navigator.clipboard.writeText(textToCopy)
      setCopied(true)
      toast.success('Copied to clipboard!')
      setTimeout(() => setCopied(false), 2000)
    } catch {
      toast.error('Clipboard permission denied in this browser.')
    }
  }

  const handleSaveToProject = async () => {
    if (!result?.content_id) return
    if (!selectedProjectId) {
      const msg = 'Select a project first to save this generated content.'
      setError(msg)
      toast.error(msg)
      return
    }

    setSaving(true)
    try {
      const updated = await assignContentToProject(result.content_id, Number(selectedProjectId))
      setResult((prev) => ({ ...prev, project_id: updated.project_id }))
      toast.success('Content saved to selected project!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <form
        onSubmit={handleGenerate}
        className="space-y-4 rounded-3xl border border-burgundy-200/80 bg-white p-6 shadow-xs lg:col-span-5"
      >
        <div className="flex items-center gap-3 border-b border-zinc-100 pb-4">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500 to-burgundy-800 text-white">
            <PenTool className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-bodoni-bold text-xl text-zinc-950">
              AI Content{' '}
              <span className="font-brand-cursive text-2xl text-burgundy-700">Editorial</span>
            </h2>
            <p className="text-xs text-zinc-500">Captions, product copy, hashtags &amp; ad copy</p>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-zinc-700">
            Save to Project (optional)
          </label>
          <select
            value={selectedProjectId}
            onChange={(e) => handleProjectSelect(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
          >
            <option value="">Standalone (or select a project)</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.project_name} ({p.business_name})
              </option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-zinc-700">Content Type *</label>
            <select
              value={form.content_type}
              onChange={(e) => setForm({ ...form, content_type: e.target.value })}
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            >
              {CONTENT_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">Tone of Voice *</label>
            <select
              value={form.tone}
              onChange={(e) => setForm({ ...form, tone: e.target.value })}
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            >
              {TONES.map((tone) => (
                <option key={tone} value={tone}>
                  {tone}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-zinc-700">
            Product or Business Description *
          </label>
          <textarea
            rows={4}
            required
            value={form.product_or_business_description}
            onChange={(e) => setForm({ ...form, product_or_business_description: e.target.value })}
            placeholder="Describe the product, launch campaign, or offer..."
            className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-zinc-700">Target Audience *</label>
          <input
            type="text"
            required
            value={form.target_audience}
            onChange={(e) => setForm({ ...form, target_audience: e.target.value })}
            placeholder="e.g., Startup founders and creative directors"
            className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
          />
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-zinc-700">
              Keywords (comma-separated)
            </label>
            <input
              type="text"
              value={form.keywordsInput}
              onChange={(e) => setForm({ ...form, keywordsInput: e.target.value })}
              placeholder="luxury, organic, glow"
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">Language</label>
            <input
              type="text"
              value={form.language}
              onChange={(e) => setForm({ ...form, language: e.target.value })}
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-xl border border-burgundy-200 bg-burgundy-50 px-3.5 py-3 text-xs text-burgundy-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
            <span>{error}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 via-burgundy-700 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 shadow-md transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin text-gold-400" />
              Generating Content...
            </>
          ) : (
            <>
              <Sparkles className="h-4 w-4 text-gold-400" />
              Generate Marketing Content
            </>
          )}
        </button>
      </form>

      {/* Output Panel */}
      <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-100 pb-4">
          <div>
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Generated Copy</h3>
            <p className="text-xs text-zinc-500">Copy to clipboard or attach to a brand project</p>
          </div>

          {result && (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleCopy}
                className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-xs font-semibold text-zinc-800 transition hover:border-burgundy-300 hover:bg-burgundy-50"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? 'Copied!' : 'Copy to Clipboard'}
              </button>

              {result.project_id ? (
                <span className="inline-flex items-center gap-1 rounded-xl border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Saved to Project #{result.project_id}
                </span>
              ) : (
                <button
                  type="button"
                  onClick={handleSaveToProject}
                  disabled={saving || !selectedProjectId}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-gold-500 px-3.5 py-2 text-xs font-bold text-zinc-950 transition hover:brightness-105 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                  Save to Project
                </button>
              )}
            </div>
          )}
        </div>

        {!result && !loading && (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-50 text-burgundy-700">
              <PenTool className="h-7 w-7" />
            </div>
            <p className="mt-4 font-bodoni-bold text-lg text-zinc-900">
              No Marketing Content Generated Yet
            </p>
            <p className="mt-1 max-w-md text-xs text-zinc-500">
              Choose a content format and tone, describe your product, and generate polished copy.
            </p>
          </div>
        )}

        {loading && (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <Loader2 className="h-8 w-8 animate-spin text-burgundy-700" />
            <p className="mt-3 text-sm font-semibold text-zinc-800">
              Writing {form.content_type} in {form.tone} tone...
            </p>
          </div>
        )}

        {result && !loading && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="rounded-full bg-burgundy-100 px-3 py-1 font-semibold text-burgundy-800">
                {result.content_type}
              </span>
              <span className="rounded-full bg-gold-100 px-3 py-1 font-semibold text-zinc-900">
                Tone: {result.tone}
              </span>
              <span className="rounded-full bg-zinc-100 px-3 py-1 font-medium text-zinc-700">
                {result.language}
              </span>
            </div>

            <div className="whitespace-pre-wrap rounded-2xl border border-zinc-200 bg-[#fcfafb] p-5 text-sm leading-relaxed text-zinc-800">
              {result.generated_text}
            </div>

            {result.call_to_action && (
              <div className="rounded-2xl border border-gold-300/70 bg-gold-100/35 p-4">
                <p className="text-xs font-semibold text-burgundy-800 uppercase">Call to Action</p>
                <p className="mt-1 text-sm font-medium text-zinc-900">{result.call_to_action}</p>
              </div>
            )}

            {result.hashtags?.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-zinc-600 uppercase">Suggested Hashtags</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {result.hashtags.map((tag) => (
                    <span
                      key={tag}
                      className="rounded-lg bg-burgundy-50 px-2.5 py-1 text-xs font-medium text-burgundy-800"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
