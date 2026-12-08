import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { Palette, Package, Globe, Loader2, AlertCircle } from 'lucide-react'
import {
  generateMoodboard,
  generatePackagingDesign,
  generateWebsiteContent,
  getApiErrorMessage,
  getAssetImageUrl,
  listProjects,
} from '../services/api'

export default function DesignLabPage() {
  const [tab, setTab] = useState('moodboard') // 'moodboard' | 'packaging' | 'website'
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Moodboard state
  const [themeDirection, setThemeDirection] = useState('')
  const [moodStyle, setMoodStyle] = useState('Luxury')
  const [moodGenImg, setMoodGenImg] = useState(false)
  const [moodResult, setMoodResult] = useState(null)

  // Packaging state
  const [productName, setProductName] = useState('')
  const [packagingType, setPackagingType] = useState('Luxury Glass Bottle & Rigid Box')
  const [pkgColors, setPkgColors] = useState('Burgundy, Gold, and Black')
  const [pkgMaterials, setPkgMaterials] = useState('Matte textured box with hot gold foil stamping')
  const [pkgGenImg, setPkgGenImg] = useState(false)
  const [pkgResult, setPkgResult] = useState(null)

  // Website state
  const [pageName, setPageName] = useState('Home')
  const [webLang, setWebLang] = useState('en')
  const [webTone, setWebTone] = useState('Luxury')
  const [webResult, setWebResult] = useState(null)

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

  const handleMoodboard = async (e) => {
    e.preventDefault()
    if (!selectedProjectId || themeDirection.trim().length < 5) {
      toast.error('Select a project and describe the moodboard theme (5+ chars).')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await generateMoodboard({
        project_id: Number(selectedProjectId),
        theme_direction: themeDirection.trim(),
        brand_style: moodStyle,
        generate_image: moodGenImg,
      })
      setMoodResult(res)
      toast.success('Moodboard generated & saved!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handlePackaging = async (e) => {
    e.preventDefault()
    if (!selectedProjectId || productName.trim().length < 2) {
      toast.error('Select a project and enter a product name.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await generatePackagingDesign({
        project_id: Number(selectedProjectId),
        product_name: productName.trim(),
        packaging_type: packagingType.trim(),
        color_preferences: pkgColors.trim(),
        material_preferences: pkgMaterials.trim(),
        generate_image: pkgGenImg,
      })
      setPkgResult(res)
      toast.success('Packaging concept generated & saved!')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handleWebsite = async (e) => {
    e.preventDefault()
    if (!selectedProjectId || pageName.trim().length < 2) {
      toast.error('Select a project and enter a page name.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await generateWebsiteContent({
        project_id: Number(selectedProjectId),
        page_name: pageName.trim(),
        language: webLang,
        tone: webTone,
      })
      setWebResult(res)
      toast.success('Website copy generated & saved!')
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
              setTab('moodboard')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'moodboard'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <Palette className="h-4 w-4 text-gold-400" />
            Moodboard Generator
          </button>
          <button
            type="button"
            onClick={() => {
              setTab('packaging')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'packaging'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <Package className="h-4 w-4 text-gold-400" />
            Packaging Designer
          </button>
          <button
            type="button"
            onClick={() => {
              setTab('website')
              setError('')
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === 'website'
                ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                : 'text-zinc-700 hover:bg-burgundy-50'
            }`}
          >
            <Globe className="h-4 w-4 text-gold-400" />
            Website Content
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

      {tab === 'moodboard' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleMoodboard}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">AI Moodboard Generator</h2>
            <textarea
              rows={4}
              required
              value={themeDirection}
              onChange={(e) => setThemeDirection(e.target.value)}
              placeholder="e.g., Candlelit velvet, antique brass bottles, deep burgundy florals, editorial studio shadows"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 text-sm outline-none focus:border-burgundy-600"
            />
            <select
              value={moodStyle}
              onChange={(e) => setMoodStyle(e.target.value)}
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600"
            >
              {['Luxury', 'Modern', 'Minimalistic', 'Vintage', 'Professional', 'Creative'].map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <label className="flex items-center gap-2 text-xs text-zinc-700">
              <input
                type="checkbox"
                checked={moodGenImg}
                onChange={(e) => setMoodGenImg(e.target.checked)}
              />
              Render hero visual via Stable Diffusion (requires image provider key)
            </label>
            <button
              type="submit"
              disabled={loading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Generate Moodboard
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Curated Moodboard</h3>
            {!moodResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Generate a curated moodboard with palette swatches, typography, and visual prompts.
              </p>
            )}
            {moodResult && !loading && (
              <div className="space-y-4 text-xs">
                <div>
                  <p className="font-bodoni-bold text-lg text-burgundy-900">{moodResult.title}</p>
                  <p className="mt-1 text-zinc-700">{moodResult.description}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {moodResult.color_palette?.map((c, idx) => (
                    <div
                      key={idx}
                      className="flex items-center gap-2 rounded-xl border border-zinc-200 px-3 py-2"
                    >
                      <span
                        className="h-5 w-5 rounded-md border border-zinc-300"
                        style={{ backgroundColor: c.hex }}
                      />
                      <div>
                        <p className="font-semibold text-zinc-900">{c.name}</p>
                        <p className="font-mono text-[10px] text-zinc-500">{c.hex}</p>
                      </div>
                    </div>
                  ))}
                </div>
                {moodResult.generated_image_url && (
                  <img
                    src={getAssetImageUrl(moodResult.generated_image_url)}
                    alt={moodResult.title}
                    className="max-h-72 rounded-2xl bg-zinc-950 object-contain"
                  />
                )}
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {moodResult.items?.map((item, idx) => (
                    <div key={idx} className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3">
                      <span className="font-semibold text-burgundy-800 uppercase">
                        {item.item_type}
                      </span>
                      <p className="mt-1 text-zinc-700">{item.visual_direction}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'packaging' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handlePackaging}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">AI Packaging Designer</h2>
            <input
              type="text"
              required
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder="Product Name (e.g., Aurelia Night Elixir)"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600"
            />
            <input
              type="text"
              required
              value={packagingType}
              onChange={(e) => setPackagingType(e.target.value)}
              placeholder="Packaging Type"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600"
            />
            <input
              type="text"
              value={pkgColors}
              onChange={(e) => setPkgColors(e.target.value)}
              placeholder="Color Preferences"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600"
            />
            <textarea
              rows={3}
              value={pkgMaterials}
              onChange={(e) => setPkgMaterials(e.target.value)}
              placeholder="Material & Finish Preferences"
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 text-sm outline-none focus:border-burgundy-600"
            />
            <label className="flex items-center gap-2 text-xs text-zinc-700">
              <input
                type="checkbox"
                checked={pkgGenImg}
                onChange={(e) => setPkgGenImg(e.target.checked)}
              />
              Render packaging mockup via Stable Diffusion (requires image provider key)
            </label>
            <button
              type="submit"
              disabled={loading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Design Packaging
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Packaging Blueprint</h3>
            {!pkgResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Create label copy, structural finish specs, and Stable Diffusion mockup prompts.
              </p>
            )}
            {pkgResult && !loading && (
              <div className="space-y-3 text-xs">
                <p className="font-bodoni-bold text-lg text-burgundy-900">
                  {pkgResult.product_name} — {pkgResult.packaging_type}
                </p>
                <div className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3.5">
                  <p className="font-semibold text-zinc-900">Front Label Copy</p>
                  <p className="mt-1 text-zinc-700">{pkgResult.front_label_copy}</p>
                </div>
                <div className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3.5">
                  <p className="font-semibold text-zinc-900">Back Label Copy</p>
                  <p className="mt-1 text-zinc-700">{pkgResult.back_label_copy}</p>
                </div>
                <div className="rounded-xl border border-zinc-200 p-3.5">
                  <p className="font-semibold text-zinc-900">Materials &amp; Finish</p>
                  <p className="mt-1 text-zinc-700">{pkgResult.material_and_finish_specs}</p>
                </div>
                {pkgResult.image_url && (
                  <img
                    src={getAssetImageUrl(pkgResult.image_url)}
                    alt={pkgResult.product_name}
                    className="max-h-72 rounded-2xl bg-zinc-950 object-contain"
                  />
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'website' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleWebsite}
            className="space-y-4 rounded-3xl border border-zinc-200 bg-white p-6 shadow-xs lg:col-span-5"
          >
            <h2 className="font-bodoni-bold text-xl text-zinc-950">Website Content Generator</h2>
            <select
              value={pageName}
              onChange={(e) => setPageName(e.target.value)}
              className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600"
            >
              <option value="Home">Home Page</option>
              <option value="About Us">About Us</option>
              <option value="Products & Services">Products &amp; Services</option>
              <option value="Contact">Contact Page</option>
            </select>
            <div className="grid grid-cols-2 gap-3">
              <select
                value={webLang}
                onChange={(e) => setWebLang(e.target.value)}
                className="rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none"
              >
                <option value="en">English (en)</option>
                <option value="te">Telugu (te)</option>
                <option value="hi">Hindi (hi)</option>
              </select>
              <select
                value={webTone}
                onChange={(e) => setWebTone(e.target.value)}
                className="rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none"
              >
                {['Luxury', 'Professional', 'Friendly', 'Creative', 'Minimalistic', 'Persuasive'].map(
                  (t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ),
                )}
              </select>
            </div>
            <button
              type="submit"
              disabled={loading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              Generate Website Page
            </button>
          </form>

          <div className="space-y-4 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
            <h3 className="font-bodoni-bold text-xl text-zinc-950">Generated Page Sections</h3>
            {!webResult && !loading && (
              <p className="py-12 text-center text-xs text-zinc-500">
                Choose a page and language to generate SEO metadata and structured copy sections.
              </p>
            )}
            {webResult && !loading && (
              <div className="space-y-3 text-xs">
                <div className="rounded-xl border border-gold-300 bg-gold-100/35 p-3.5">
                  <p className="font-semibold text-zinc-900">SEO Title: {webResult.meta_title}</p>
                  <p className="mt-1 text-zinc-700">{webResult.meta_description}</p>
                </div>
                {webResult.sections?.map((sec, idx) => (
                  <div key={idx} className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3.5">
                    <span className="font-semibold text-burgundy-800 uppercase">
                      {sec.section_type}
                    </span>
                    <p className="mt-1 font-bodoni-bold text-base text-zinc-950">{sec.heading}</p>
                    <p className="mt-1 whitespace-pre-wrap text-zinc-700">{sec.content}</p>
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
