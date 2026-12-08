import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import {
  Image,
  Download,
  RefreshCw,
  Save,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Sparkles,
  History,
} from 'lucide-react'
import {
  assignVisualToProject,
  generateVisualByType,
  getApiErrorMessage,
  getAssetImageUrl,
  getVisualHistory,
  listProjects,
  regenerateVisualAsset,
} from '../services/api'

const ASSET_OPTIONS = [
  {
    id: 'logo',
    label: 'Brand Logo',
    backendType: 'Brand logo',
    defaultAspect: 'square',
    hint: 'Square 1024×1024 crest, monogram, or emblem',
  },
  {
    id: 'poster',
    label: 'Promotional Poster',
    backendType: 'Promotional poster',
    defaultAspect: 'portrait',
    hint: 'Portrait 896×1152 campaign poster',
  },
  {
    id: 'social-post',
    label: 'Instagram Post',
    backendType: 'Instagram post',
    defaultAspect: 'square',
    hint: 'Square 1024×1024 or Portrait 896×1152 social graphic',
  },
  {
    id: 'banner',
    label: 'Web / Ad Banner',
    backendType: 'Social media banner',
    defaultAspect: 'landscape',
    hint: 'Landscape 1344×768 header or ad banner',
  },
  {
    id: 'packaging',
    label: 'Packaging Design',
    backendType: 'Product promotional image',
    defaultAspect: 'square',
    hint: 'Square 1024×1024 product & packaging concept',
  },
]

const BRAND_STYLES = [
  'Luxury',
  'Modern',
  'Minimalistic',
  'Vintage',
  'Professional',
  'Creative',
]

const COLOR_PRESETS = [
  'Burgundy, Gold, and Black',
  'Ivory, Champagne Gold, and Charcoal',
  'Deep Emerald, Gold, and Obsidian',
  'Royal Plum, Silver, and Midnight Black',
]

export default function VisualStudioPage() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [assetOptionId, setAssetOptionId] = useState('logo')

  const [form, setForm] = useState({
    brand_name: '',
    industry: '',
    business_description: '',
    prompt: '',
    brand_style: 'Luxury',
    color_preferences: COLOR_PRESETS[0],
    aspect_ratio: 'square',
    product_name: '',
    promo_text: '',
    packaging_type: 'Luxury Rigid Box & Glass Bottle',
  })

  const [loading, setLoading] = useState(false)
  const [regenerating, setRegenerating] = useState(false)
  const [saving, setSaving] = useState(false)
  const [loadingHistory, setLoadingHistory] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])

  const currentOption = ASSET_OPTIONS.find((opt) => opt.id === assetOptionId) || ASSET_OPTIONS[0]

  const fetchHistory = useCallback(async (projectId) => {
    if (!projectId) {
      setHistory([])
      return
    }
    setLoadingHistory(true)
    try {
      const rows = await getVisualHistory(projectId)
      setHistory(rows)
    } catch {
      setHistory([])
    } finally {
      setLoadingHistory(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (!active) return
        setProjects(data)
        if (data.length > 0) {
          const first = data[0]
          setSelectedProjectId(String(first.id))
          setForm((prev) => ({
            ...prev,
            brand_name: first.business_name,
            industry: first.industry,
            business_description: first.business_description,
            brand_style: BRAND_STYLES.includes(first.brand_style) ? first.brand_style : 'Luxury',
          }))
          fetchHistory(first.id)
        }
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [fetchHistory])

  const handleProjectChange = (projectId) => {
    setSelectedProjectId(projectId)
    const found = projects.find((p) => String(p.id) === String(projectId))
    if (found) {
      setForm((prev) => ({
        ...prev,
        brand_name: found.business_name,
        industry: found.industry,
        business_description: found.business_description,
        brand_style: BRAND_STYLES.includes(found.brand_style) ? found.brand_style : prev.brand_style,
      }))
      fetchHistory(found.id)
    } else {
      setHistory([])
    }
  }

  const handleAssetOptionChange = (optId) => {
    setAssetOptionId(optId)
    const found = ASSET_OPTIONS.find((o) => o.id === optId)
    if (found) {
      setForm((prev) => ({ ...prev, aspect_ratio: found.defaultAspect }))
    }
  }

  const buildRequestPayload = () => {
    const base = {
      project_id: selectedProjectId ? Number(selectedProjectId) : null,
      brand_name: form.brand_name.trim() || null,
      industry: form.industry.trim() || null,
      business_description: form.business_description.trim() || null,
      prompt: form.prompt.trim(),
      brand_style: form.brand_style,
      color_preferences: form.color_preferences.trim() || 'Burgundy, Gold, and Black',
    }

    if (assetOptionId === 'poster') {
      return {
        ...base,
        product_name: form.product_name.trim() || null,
        promo_text: form.promo_text.trim() || null,
      }
    }
    if (assetOptionId === 'social-post') {
      return {
        ...base,
        platform: 'Instagram',
        aspect_ratio: form.aspect_ratio === 'portrait' ? 'portrait' : 'square',
      }
    }
    if (assetOptionId === 'banner') {
      return {
        ...base,
        aspect_ratio: form.aspect_ratio === 'square' ? 'square' : 'landscape',
      }
    }
    if (assetOptionId === 'packaging') {
      return {
        ...base,
        product_name: form.product_name.trim(),
        packaging_type: form.packaging_type.trim() || 'Luxury Box',
      }
    }
    return base
  }

  const validateInputs = () => {
    if (!selectedProjectId && form.brand_name.trim().length < 2) {
      return 'Select a brand project or enter a Brand Name (at least 2 characters).'
    }
    if (form.prompt.trim().length < 3) {
      return 'Enter a visual description/prompt of at least 3 characters.'
    }
    if (assetOptionId === 'packaging' && form.product_name.trim().length < 2) {
      return 'Product Name is required for packaging designs.'
    }
    return ''
  }

  const handleGenerate = async (e) => {
    e.preventDefault()
    const validationErr = validateInputs()
    if (validationErr) {
      setError(validationErr)
      toast.error(validationErr)
      return
    }

    setLoading(true)
    setError('')
    try {
      const payload = buildRequestPayload()
      const data = await generateVisualByType(assetOptionId, payload)
      setResult(data)
      toast.success(`${currentOption.label} generated via Qwen + Stability AI!`)
      if (selectedProjectId) {
        fetchHistory(selectedProjectId)
      }
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handleRegenerate = async () => {
    const validationErr = validateInputs()
    if (validationErr) {
      setError(validationErr)
      toast.error(validationErr)
      return
    }

    setRegenerating(true)
    setError('')
    try {
      const data = await regenerateVisualAsset({
        project_id: selectedProjectId ? Number(selectedProjectId) : null,
        brand_name: form.brand_name.trim() || null,
        industry: form.industry.trim() || null,
        business_description: form.business_description.trim() || null,
        prompt: form.prompt.trim(),
        brand_style: form.brand_style,
        color_preferences: form.color_preferences.trim() || 'Burgundy, Gold, and Black',
        asset_type: currentOption.backendType,
        aspect_ratio: form.aspect_ratio,
        product_name: form.product_name.trim() || null,
        promo_text: form.promo_text.trim() || null,
        packaging_type: form.packaging_type.trim() || null,
      })
      setResult(data)
      toast.success('Alternative design generated!')
      if (selectedProjectId) {
        fetchHistory(selectedProjectId)
      }
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setRegenerating(false)
    }
  }

  const handleDownloadImage = async () => {
    if (!result?.image_url) return
    const url = getAssetImageUrl(result.image_url)
    try {
      const response = await fetch(url)
      if (!response.ok) throw new Error('Download failed')
      const blob = await response.blob()
      const blobUrl = window.URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = blobUrl
      anchor.download = `${assetOptionId}_${result.asset_id}.png`
      document.body.appendChild(anchor)
      anchor.click()
      anchor.remove()
      window.URL.revokeObjectURL(blobUrl)
      toast.success('Image downloaded!')
    } catch {
      window.open(url, '_blank', 'noreferrer')
    }
  }

  const handleSaveToProject = async () => {
    if (!result?.asset_id || !selectedProjectId) {
      toast.error('Please select a project first.')
      return
    }
    setSaving(true)
    try {
      const updated = await assignVisualToProject(result.asset_id, Number(selectedProjectId))
      setResult((prev) => ({ ...prev, project_id: updated.project_id }))
      toast.success('Visual asset saved to project history!')
      fetchHistory(selectedProjectId)
    } catch (err) {
      toast.error(getApiErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const isBusy = loading || regenerating
  const imageSrc = result ? getAssetImageUrl(result.image_url) : ''

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Generation Form */}
        <form
          onSubmit={handleGenerate}
          className="space-y-4 rounded-3xl border border-burgundy-200/80 bg-white p-6 shadow-xs lg:col-span-5"
        >
          <div className="flex items-center gap-3 border-b border-zinc-100 pb-4">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-zinc-950 to-burgundy-800 text-gold-400">
              <Image className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-bodoni-bold text-xl text-zinc-950">
                Visual Asset{' '}
                <span className="font-brand-cursive text-2xl text-burgundy-700">Atelier</span>
              </h2>
              <p className="text-xs text-zinc-500">
                Groq Qwen prompt engineering + Stability AI rendering
              </p>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">
              Brand / Project Selection
            </label>
            <select
              value={selectedProjectId}
              onChange={(e) => handleProjectChange(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            >
              <option value="">Custom Brand (Enter below)</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.project_name} ({p.business_name})
                </option>
              ))}
            </select>
          </div>

          {/* Asset Type Selector */}
          <div>
            <label className="block text-xs font-semibold text-zinc-700">Asset Type *</label>
            <div className="mt-1.5 grid grid-cols-2 gap-2 sm:grid-cols-3">
              {ASSET_OPTIONS.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => handleAssetOptionChange(opt.id)}
                  className={`rounded-xl border px-3 py-2 text-left text-xs font-semibold transition ${
                    assetOptionId === opt.id
                      ? 'border-gold-400 bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200 shadow-xs'
                      : 'border-zinc-200 bg-zinc-50 text-zinc-700 hover:border-burgundy-300'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
            <p className="mt-1 text-[11px] text-zinc-500">{currentOption.hint}</p>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-zinc-700">Brand Name</label>
              <input
                type="text"
                value={form.brand_name}
                onChange={(e) => setForm({ ...form, brand_name: e.target.value })}
                placeholder="e.g., Velvet Aurelia"
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">Industry</label>
              <input
                type="text"
                value={form.industry}
                onChange={(e) => setForm({ ...form, industry: e.target.value })}
                placeholder="e.g., Luxury Skincare"
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              />
            </div>
          </div>

          {(assetOptionId === 'poster' || assetOptionId === 'packaging') && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-zinc-700">
                  Product Name {assetOptionId === 'packaging' ? '*' : ''}
                </label>
                <input
                  type="text"
                  value={form.product_name}
                  onChange={(e) => setForm({ ...form, product_name: e.target.value })}
                  placeholder="e.g., Aurelia Night Serum"
                  className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                />
              </div>

              {assetOptionId === 'poster' ? (
                <div>
                  <label className="block text-xs font-semibold text-zinc-700">
                    Promotional Theme / Text
                  </label>
                  <input
                    type="text"
                    value={form.promo_text}
                    onChange={(e) => setForm({ ...form, promo_text: e.target.value })}
                    placeholder="e.g., Winter Gold Edition"
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                </div>
              ) : (
                <div>
                  <label className="block text-xs font-semibold text-zinc-700">
                    Packaging Type
                  </label>
                  <input
                    type="text"
                    value={form.packaging_type}
                    onChange={(e) => setForm({ ...form, packaging_type: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                </div>
              )}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-zinc-700">Brand Style *</label>
              <select
                value={form.brand_style}
                onChange={(e) => setForm({ ...form, brand_style: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              >
                {BRAND_STYLES.map((style) => (
                  <option key={style} value={style}>
                    {style}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">Format / Aspect</label>
              <select
                value={form.aspect_ratio}
                onChange={(e) => setForm({ ...form, aspect_ratio: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              >
                <option value="square">Square (1024×1024)</option>
                <option value="portrait">Portrait (896×1152)</option>
                <option value="landscape">Landscape (1344×768)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">Color Selection</label>
            <input
              type="text"
              value={form.color_preferences}
              onChange={(e) => setForm({ ...form, color_preferences: e.target.value })}
              placeholder="Burgundy, Gold, and Black"
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
            <div className="mt-2 flex flex-wrap gap-1.5">
              {COLOR_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => setForm({ ...form, color_preferences: preset })}
                  className="rounded-lg border border-zinc-200 bg-zinc-50 px-2 py-1 text-[11px] text-zinc-600 hover:border-gold-400 hover:text-burgundy-800"
                >
                  {preset}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">
              Visual Description / Prompt *
            </label>
            <textarea
              rows={3}
              required
              value={form.prompt}
              onChange={(e) => setForm({ ...form, prompt: e.target.value })}
              placeholder="Describe the emblem, scene, composition, or subject..."
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-xl border border-burgundy-200 bg-burgundy-50 px-3.5 py-3 text-xs text-burgundy-900"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
              <div>
                <p className="font-semibold">Generation Error</p>
                <p className="mt-0.5">{error}</p>
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={isBusy}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 via-burgundy-700 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 shadow-md transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin text-gold-400" />
                Engineering Prompt &amp; Rendering...
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4 text-gold-400" />
                Generate {currentOption.label}
              </>
            )}
          </button>
        </form>

        {/* Preview & Actions Panel */}
        <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-100 pb-4">
            <div>
              <h3 className="font-bodoni-bold text-xl text-zinc-950">Generated Visual Preview</h3>
              <p className="text-xs text-zinc-500">
                Saved in <code className="text-burgundy-700">backend/uploads/visuals/</code> &amp; SQLite
              </p>
            </div>

            {result && (
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={handleRegenerate}
                  disabled={isBusy}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-xs font-semibold text-zinc-800 transition hover:border-burgundy-300 hover:bg-burgundy-50 disabled:opacity-60"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
                  Regenerate
                </button>

                <button
                  type="button"
                  onClick={handleDownloadImage}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-gold-400 bg-gold-100/50 px-3.5 py-2 text-xs font-semibold text-zinc-950 transition hover:bg-gold-200/70"
                >
                  <Download className="h-3.5 w-3.5 text-burgundy-800" />
                  Download PNG
                </button>

                {result.project_id ? (
                  <span className="inline-flex items-center gap-1 rounded-xl border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Saved (#{result.project_id})
                  </span>
                ) : (
                  <button
                    type="button"
                    onClick={handleSaveToProject}
                    disabled={saving || !selectedProjectId}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-gold-500 px-3.5 py-2 text-xs font-bold text-zinc-950 transition hover:brightness-105 disabled:opacity-50"
                  >
                    {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                    Save to Project
                  </button>
                )}
              </div>
            )}
          </div>

          {!result && !isBusy && (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-burgundy-50 text-burgundy-700">
                <Image className="h-7 w-7" />
              </div>
              <p className="mt-4 font-bodoni-bold text-lg text-zinc-900">
                Ready to Craft Your Brand Visual
              </p>
              <p className="mt-1 max-w-md text-xs text-zinc-500">
                Groq Qwen (<code className="text-burgundy-700">qwen/qwen3.8-27b</code>) engineers a
                detailed visual prompt from your brand identity, then Stability AI renders your asset.
              </p>
            </div>
          )}

          {isBusy && (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <Loader2 className="h-9 w-9 animate-spin text-burgundy-700" />
              <p className="mt-3 text-sm font-semibold text-zinc-800">
                {regenerating ? 'Regenerating alternative design...' : `Creating ${currentOption.label}...`}
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                Step 1: Qwen prompt engineering · Step 2: Stability AI rendering
              </p>
            </div>
          )}

          {result && !isBusy && (
            <div className="space-y-4">
              <div className="overflow-hidden rounded-2xl border border-gold-300/70 bg-zinc-950 p-3 text-center">
                <img
                  src={imageSrc}
                  alt={result.engineered_prompt}
                  className="mx-auto max-h-96 rounded-xl object-contain"
                />
              </div>

              <div className="space-y-2 rounded-2xl border border-zinc-200 bg-[#fcfafb] p-4 text-xs text-zinc-700">
                <p>
                  <strong>Provider / Model:</strong> {result.provider} ({result.model}) ·{' '}
                  <strong>Dimensions:</strong> {result.width}×{result.height}
                </p>
                <p>
                  <strong>Qwen Engineered Prompt:</strong> {result.engineered_prompt}
                </p>
                {result.design_notes && (
                  <p className="text-burgundy-800">
                    <strong>Design Rationale:</strong> {result.design_notes}
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Generation History */}
      <section className="rounded-3xl border border-zinc-200/80 bg-white p-6 shadow-xs">
        <div className="flex items-center justify-between border-b border-zinc-100 pb-4">
          <div className="flex items-center gap-2">
            <History className="h-5 w-5 text-burgundy-700" />
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Generation History</h3>
          </div>
          {selectedProjectId && (
            <span className="text-xs text-zinc-500">Project #{selectedProjectId}</span>
          )}
        </div>

        {loadingHistory ? (
          <div className="flex items-center gap-2 py-8 text-xs text-zinc-500">
            <Loader2 className="h-4 w-4 animate-spin text-burgundy-700" />
            Loading visual history...
          </div>
        ) : history.length === 0 ? (
          <p className="py-8 text-center text-xs text-zinc-500">
            {selectedProjectId
              ? 'No visual assets saved for this project yet.'
              : 'Select a project above to view saved visual generation history.'}
          </p>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {history.map((item) => (
              <div
                key={item.id}
                className="flex flex-col justify-between rounded-2xl border border-zinc-200 bg-[#fcfafb] p-3 text-xs"
              >
                <div>
                  <img
                    src={getAssetImageUrl(item.image_url)}
                    alt={item.asset_type}
                    className="h-40 w-full rounded-xl bg-zinc-950 object-contain"
                  />
                  <p className="mt-2 font-semibold text-burgundy-800">{item.asset_type}</p>
                  <p className="mt-1 line-clamp-2 text-zinc-600">{item.prompt}</p>
                </div>
                <a
                  href={getAssetImageUrl(item.image_url)}
                  download
                  target="_blank"
                  rel="noreferrer"
                  className="mt-3 inline-flex items-center justify-center gap-1 rounded-lg border border-zinc-200 bg-white py-1.5 font-semibold text-zinc-800 hover:border-gold-400"
                >
                  <Download className="h-3.5 w-3.5" />
                  Download
                </a>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
