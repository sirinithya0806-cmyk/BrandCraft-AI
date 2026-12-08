import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { Megaphone, Loader2, AlertCircle, Sparkles, Copy } from 'lucide-react'
import {
  generateCampaign,
  getApiErrorMessage,
  listCampaigns,
  listProjects,
} from '../services/api'

export default function CampaignStudioPage() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [form, setForm] = useState({
    campaign_name: '',
    campaign_topic: '',
    campaign_type: 'Product Launch',
    language: 'en',
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (!active) return
        setProjects(data)
        if (data.length > 0) {
          const pid = String(data[0].id)
          setSelectedProjectId(pid)
          listCampaigns(pid)
            .then((items) => {
              if (active) setHistory(items)
            })
            .catch(() => {})
        }
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  const handleProjectChange = async (pid) => {
    setSelectedProjectId(pid)
    setResult(null)
    if (!pid) {
      setHistory([])
      return
    }
    try {
      setHistory(await listCampaigns(pid))
    } catch {
      setHistory([])
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!selectedProjectId) {
      toast.error('Create or select a project first.')
      return
    }
    if (form.campaign_name.trim().length < 2 || form.campaign_topic.trim().length < 3) {
      toast.error('Provide a valid campaign name and topic.')
      return
    }

    setLoading(true)
    setError('')
    try {
      const data = await generateCampaign({
        project_id: Number(selectedProjectId),
        campaign_name: form.campaign_name.trim(),
        campaign_topic: form.campaign_topic.trim(),
        campaign_type: form.campaign_type,
        language: form.language,
      })
      setResult(data)
      setHistory(await listCampaigns(selectedProjectId))
      toast.success('Marketing campaign generated and saved!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-3xl border border-burgundy-200/80 bg-white p-6 shadow-xs lg:col-span-5"
      >
        <div className="flex items-center gap-3 border-b border-zinc-100 pb-4">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-burgundy-800 to-zinc-950 text-gold-400">
            <Megaphone className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-bodoni-bold text-xl text-zinc-950">
              Campaign{' '}
              <span className="font-brand-cursive text-2xl text-burgundy-700">Generator</span>
            </h2>
            <p className="text-xs text-zinc-500">Multi-channel campaigns saved to SQLite</p>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-zinc-700">Project *</label>
          <select
            value={selectedProjectId}
            onChange={(e) => handleProjectChange(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
          >
            {projects.length === 0 && <option value="">No projects available</option>}
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.project_name} ({p.business_name})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-zinc-700">Campaign Name *</label>
          <input
            type="text"
            required
            value={form.campaign_name}
            onChange={(e) => setForm({ ...form, campaign_name: e.target.value })}
            placeholder="e.g., Winter Gold Collection"
            className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-zinc-700">Campaign Topic *</label>
          <textarea
            rows={3}
            required
            value={form.campaign_topic}
            onChange={(e) => setForm({ ...form, campaign_topic: e.target.value })}
            placeholder="Describe the offer, launch story, or seasonal focus..."
            className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
          />
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-zinc-700">Campaign Type</label>
            <select
              value={form.campaign_type}
              onChange={(e) => setForm({ ...form, campaign_type: e.target.value })}
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            >
              <option value="Product Launch">Product Launch</option>
              <option value="Brand Awareness">Brand Awareness</option>
              <option value="Seasonal Sale">Seasonal Sale</option>
              <option value="Social Media Blitz">Social Media Blitz</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-zinc-700">Language</label>
            <select
              value={form.language}
              onChange={(e) => setForm({ ...form, language: e.target.value })}
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            >
              <option value="en">English (en)</option>
              <option value="te">Telugu (te)</option>
              <option value="hi">Hindi (hi)</option>
            </select>
          </div>
        </div>

        {error && (
          <div className="flex items-start gap-2 rounded-xl border border-burgundy-200 bg-burgundy-50 px-3.5 py-3 text-xs text-burgundy-900">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
            <span>{error}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={loading || !selectedProjectId}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 transition hover:brightness-110 disabled:opacity-60"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4 text-gold-400" />}
          Generate Campaign
        </button>
      </form>

      <div className="space-y-5 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
        <h3 className="font-bodoni-bold text-xl text-zinc-950">Campaign Deliverables</h3>

        {loading && (
          <div className="flex items-center justify-center gap-2 py-12 text-sm text-zinc-600">
            <Loader2 className="h-5 w-5 animate-spin text-burgundy-700" />
            Building campaign strategy &amp; deliverables with Groq AI...
          </div>
        )}

        {!loading && result && (
          <div className="space-y-4">
            <div className="rounded-2xl border border-burgundy-200 bg-burgundy-50/40 p-4 text-xs">
              <p className="font-bold text-burgundy-900">{result.campaign_name}</p>
              <p className="mt-1 text-zinc-700">{result.campaign_strategy}</p>
            </div>
            {result.deliverables?.map((item, idx) => (
              <div key={idx} className="rounded-2xl border border-zinc-200 bg-[#fcfafb] p-4 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-burgundy-800">{item.content_type}</span>
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard.writeText(item.content_text)
                      toast.success('Copied deliverable!')
                    }}
                    className="inline-flex items-center gap-1 text-zinc-600 hover:text-burgundy-800"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    Copy
                  </button>
                </div>
                <p className="mt-2 whitespace-pre-wrap text-sm text-zinc-800">{item.content_text}</p>
                {item.hashtags?.length > 0 && (
                  <p className="mt-2 text-burgundy-700">{item.hashtags.join(' ')}</p>
                )}
              </div>
            ))}
          </div>
        )}

        {!loading && !result && history.length === 0 && (
          <p className="py-12 text-center text-xs text-zinc-500">
            No campaigns generated yet for this project.
          </p>
        )}

        {history.length > 0 && (
          <div className="border-t border-zinc-100 pt-4">
            <p className="text-xs font-semibold text-zinc-500 uppercase">Saved Campaign History</p>
            <div className="mt-2 space-y-2">
              {history.map((c) => (
                <button
                  key={c.campaign_id}
                  type="button"
                  onClick={() => setResult(c)}
                  className="flex w-full items-center justify-between rounded-xl border border-zinc-200 px-3.5 py-2.5 text-left text-xs hover:border-gold-400"
                >
                  <span className="font-semibold text-zinc-900">{c.campaign_name}</span>
                  <span className="text-zinc-500">{c.campaign_type}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
