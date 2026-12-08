import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import {
  Sparkles,
  RefreshCw,
  Save,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Wand2,
  Trash2,
  FolderOpen,
  Palette,
  Type,
  PencilLine,
  Plus,
} from 'lucide-react'
import {
  deleteBrandIdentity,
  deleteProject,
  generateBrandIdentity,
  getApiErrorMessage,
  getProjectBrandDossier,
  listProjects,
  saveFullBrandIdentity,
  updateBrandIdentity,
} from '../services/api'

const INDUSTRIES = [
  'Luxury Skincare & Beauty',
  'Fashion & Apparel',
  'Food, Beverage & Coffee',
  'Technology & SaaS',
  'Health & Wellness',
  'E-Commerce & Retail',
  'Creative Agency & Media',
  'Hospitality & Travel',
  'Handmade & Artisanal',
]

const BRAND_STYLES = [
  'Luxury',
  'Modern',
  'Minimalistic',
  'Vintage',
  'Professional',
  'Creative',
]

const DEFAULT_COLORS = [
  { color_name: 'Royal Burgundy', hex_code: '#731430', color_type: 'primary' },
  { color_name: 'Imperial Gold', hex_code: '#D4AF37', color_type: 'secondary' },
  { color_name: 'Obsidian Black', hex_code: '#0B0A0D', color_type: 'accent' },
]

const DEFAULT_FONTS = [
  { font_name: 'Bodoni MT', font_type: 'serif', usage_type: 'heading' },
  { font_name: 'Plus Jakarta Sans', font_type: 'sans-serif', usage_type: 'body' },
  { font_name: 'Great Vibes', font_type: 'cursive', usage_type: 'accent' },
]

export default function BrandIdentityPage() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [savedDossier, setSavedDossier] = useState(null)
  const [loadingDossier, setLoadingDossier] = useState(false)

  const [form, setForm] = useState({
    project_name: '',
    business_name: '',
    business_description: '',
    industry: INDUSTRIES[0],
    target_audience: '',
    brand_style: 'Luxury',
    language: 'en',
  })

  // Editable Brand Identity + Guidelines + Palette + Typography state
  const [editingIdentityId, setEditingIdentityId] = useState(null)
  const [draft, setDraft] = useState({
    brand_names: [],
    slogans: [],
    taglines: [],
    mission: '',
    vision: '',
    brand_story: '',
    brand_personality: '',
    brand_positioning: '',
    brand_voice: 'Poetic, authoritative, and warm',
    tone: 'Refined Luxury Editorial',
    guidelines_notes: '',
    marketing_suggestions: [],
    colors: DEFAULT_COLORS,
    fonts: DEFAULT_FONTS,
  })

  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const refreshProjects = useCallback(async () => {
    try {
      const data = await listProjects()
      setProjects(data)
      return data
    } catch {
      return []
    }
  }, [])

  useEffect(() => {
    refreshProjects()
  }, [refreshProjects])

  const hydrateDraftFromDossier = (dossier, identityRecord = null) => {
    const activeIdentity = identityRecord || dossier.identities?.[0] || null
    const guide = dossier.guidelines?.[0]
    setEditingIdentityId(activeIdentity?.identity_id || null)
    setDraft({
      brand_names: activeIdentity?.brand_names || [dossier.project.business_name],
      slogans: activeIdentity?.slogans?.length
        ? activeIdentity.slogans
        : activeIdentity?.slogan
          ? [activeIdentity.slogan]
          : [],
      taglines: activeIdentity?.taglines?.length
        ? activeIdentity.taglines
        : activeIdentity?.tagline
          ? [activeIdentity.tagline]
          : [],
      mission: activeIdentity?.mission || '',
      vision: activeIdentity?.vision || '',
      brand_story: activeIdentity?.brand_story || '',
      brand_personality:
        activeIdentity?.brand_personality || guide?.personality || '',
      brand_positioning:
        activeIdentity?.brand_positioning ||
        guide?.design_rules?.brand_positioning ||
        '',
      brand_voice: guide?.brand_voice || 'Poetic, authoritative, and warm',
      tone: guide?.tone || 'Refined Luxury Editorial',
      guidelines_notes: guide?.design_rules?.notes || '',
      marketing_suggestions: [],
      colors:
        dossier.colors?.length > 0
          ? dossier.colors.map((c) => ({
              color_name: c.color_name,
              hex_code: c.hex_code,
              color_type: c.color_type,
            }))
          : DEFAULT_COLORS,
      fonts:
        dossier.fonts?.length > 0
          ? dossier.fonts.map((f) => ({
              font_name: f.font_name,
              font_type: f.font_type,
              usage_type: f.usage_type,
            }))
          : DEFAULT_FONTS,
    })
  }

  const loadProjectDossier = useCallback(async (projectId) => {
    if (!projectId) {
      setSavedDossier(null)
      setEditingIdentityId(null)
      return
    }
    setLoadingDossier(true)
    setError('')
    try {
      const dossier = await getProjectBrandDossier(projectId)
      setSavedDossier(dossier)
      const p = dossier.project
      setForm({
        project_name: p.project_name || '',
        business_name: p.business_name || '',
        business_description: p.business_description || '',
        industry: p.industry || INDUSTRIES[0],
        target_audience: p.target_audience || '',
        brand_style: BRAND_STYLES.includes(p.brand_style) ? p.brand_style : 'Luxury',
        language: dossier.identities?.[0]?.language || 'en',
      })
      if (dossier.identities?.length > 0 || dossier.colors?.length > 0 || dossier.guidelines?.length > 0) {
        hydrateDraftFromDossier(dossier)
      } else {
        setEditingIdentityId(null)
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err))
    } finally {
      setLoadingDossier(false)
    }
  }, [])

  const handleProjectSelect = (projectId) => {
    setSelectedProjectId(projectId)
    if (!projectId) {
      setSavedDossier(null)
      setEditingIdentityId(null)
      setForm({
        project_name: '',
        business_name: '',
        business_description: '',
        industry: INDUSTRIES[0],
        target_audience: '',
        brand_style: 'Luxury',
        language: 'en',
      })
      return
    }
    loadProjectDossier(projectId)
  }

  const validateForm = () => {
    if (form.business_name.trim().length < 2) {
      return 'Business name must be at least 2 characters.'
    }
    if (form.business_description.trim().length < 10) {
      return 'Business description must be at least 10 characters.'
    }
    if (form.industry.trim().length < 2) {
      return 'Please select or enter an industry.'
    }
    if (form.target_audience.trim().length < 2) {
      return 'Target audience must be at least 2 characters.'
    }
    return ''
  }

  const handleGenerate = async (e) => {
    if (e) e.preventDefault()
    const validationError = validateForm()
    if (validationError) {
      setError(validationError)
      toast.error(validationError)
      return
    }

    setLoading(true)
    setError('')
    try {
      const payload = {
        project_id: selectedProjectId ? Number(selectedProjectId) : null,
        business_name: form.business_name.trim(),
        business_description: form.business_description.trim(),
        industry: form.industry.trim(),
        target_audience: form.target_audience.trim(),
        brand_style: form.brand_style,
        language: form.language,
      }
      const data = await generateBrandIdentity(payload)
      setEditingIdentityId(data.identity_id || null)
      setDraft((prev) => ({
        ...prev,
        brand_names: data.brand_names || [],
        slogans: data.slogans || [],
        taglines: data.taglines || [],
        mission: data.mission || '',
        vision: data.vision || '',
        brand_story: data.brand_story || '',
        brand_personality: data.brand_personality || '',
        brand_positioning: data.brand_positioning || '',
        marketing_suggestions: data.marketing_suggestions || [],
      }))
      if (selectedProjectId) {
        await loadProjectDossier(selectedProjectId)
        toast.success('Brand identity generated! Review details and click Save Brand Profile.')
      } else {
        toast.success('Brand identity generated! Click Save Brand Profile to store it permanently.')
      }
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const handleSaveBrandProfile = async () => {
    const validationError = validateForm()
    if (validationError) {
      setError(validationError)
      toast.error(validationError)
      return
    }
    if (draft.mission.trim().length < 5 || draft.vision.trim().length < 5) {
      const msg = 'Mission and Vision must each be at least 5 characters before saving.'
      setError(msg)
      toast.error(msg)
      return
    }

    setSaving(true)
    setError('')
    try {
      const payload = {
        identity_id: editingIdentityId || null,
        project_id: selectedProjectId ? Number(selectedProjectId) : null,
        project_name: (form.project_name || `${form.business_name} Brand`).trim(),
        business_name: form.business_name.trim(),
        business_description: form.business_description.trim(),
        industry: form.industry.trim(),
        target_audience: form.target_audience.trim(),
        brand_style: form.brand_style,
        language: form.language,
        brand_names: draft.brand_names.length ? draft.brand_names : [form.business_name.trim()],
        slogans: draft.slogans,
        taglines: draft.taglines,
        mission: draft.mission.trim(),
        vision: draft.vision.trim(),
        brand_story: draft.brand_story.trim() || null,
        brand_personality: draft.brand_personality.trim() || null,
        brand_positioning: draft.brand_positioning.trim() || null,
        brand_voice: draft.brand_voice.trim() || null,
        tone: draft.tone.trim() || null,
        guidelines_notes: draft.guidelines_notes.trim() || null,
        colors: draft.colors.filter((c) => /^#[0-9A-Fa-f]{6}$/.test(c.hex_code)),
        fonts: draft.fonts.filter((f) => f.font_name.trim().length > 0),
      }

      const dossier = editingIdentityId
        ? await updateBrandIdentity(editingIdentityId, payload)
        : await saveFullBrandIdentity(payload)

      setSavedDossier(dossier)
      setSelectedProjectId(String(dossier.project.id))
      hydrateDraftFromDossier(dossier, dossier.identities?.[0])
      await refreshProjects()
      toast.success(
        `Brand profile saved to "${dossier.project.project_name}" with guidelines, palette, and fonts!`,
      )
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setSaving(false)
    }
  }

  const handleDeleteIdentity = async (identityId) => {
    if (!window.confirm('Delete this saved brand identity version?')) return
    try {
      await deleteBrandIdentity(identityId)
      toast.success('Brand identity removed.')
      if (selectedProjectId) {
        await loadProjectDossier(selectedProjectId)
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err))
    }
  }

  const handleDeleteSelectedProject = async () => {
    if (!selectedProjectId) return
    const current = projects.find((p) => String(p.id) === String(selectedProjectId))
    if (
      !window.confirm(
        `Permanently delete project "${current?.project_name || selectedProjectId}" and all its brand records?`,
      )
    ) {
      return
    }
    try {
      await deleteProject(Number(selectedProjectId))
      toast.success('Project deleted.')
      handleProjectSelect('')
      await refreshProjects()
    } catch (err) {
      toast.error(getApiErrorMessage(err))
    }
  }

  const updateColor = (idx, field, value) => {
    setDraft((prev) => ({
      ...prev,
      colors: prev.colors.map((c, i) => (i === idx ? { ...c, [field]: value } : c)),
    }))
  }

  const updateFont = (idx, field, value) => {
    setDraft((prev) => ({
      ...prev,
      fonts: prev.fonts.map((f, i) => (i === idx ? { ...f, [field]: value } : f)),
    }))
  }

  const hasEditableContent =
    draft.mission.trim().length > 0 ||
    draft.vision.trim().length > 0 ||
    draft.brand_names.length > 0

  return (
    <div className="space-y-6">
      {/* Saved Projects Switcher Bar */}
      <section className="rounded-3xl border border-gold-300/60 bg-white p-5 shadow-xs">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-burgundy-50 text-burgundy-700">
              <FolderOpen className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-bodoni-bold text-base text-zinc-950">
                Saved Brand Workspaces
              </h3>
              <p className="text-xs text-zinc-500">
                Reopen an existing brand to edit its identity, colors, typography, and guidelines—or start fresh.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedProjectId}
              onChange={(e) => handleProjectSelect(e.target.value)}
              className="rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs font-medium text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
            >
              <option value="">+ New Brand Project</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.project_name} ({p.business_name})
                </option>
              ))}
            </select>

            {selectedProjectId && (
              <button
                type="button"
                onClick={handleDeleteSelectedProject}
                className="inline-flex items-center gap-1.5 rounded-xl border border-burgundy-200 bg-burgundy-50 px-3 py-2 text-xs font-semibold text-burgundy-800 transition hover:bg-burgundy-100"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Delete Project
              </button>
            )}
          </div>
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Input Form */}
        <form
          onSubmit={handleGenerate}
          className="space-y-4 rounded-3xl border border-burgundy-200/80 bg-white p-6 shadow-xs lg:col-span-5"
        >
          <div className="flex items-center gap-3 border-b border-zinc-100 pb-4">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-burgundy-800 to-zinc-950 text-gold-400">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-bodoni-bold text-xl text-zinc-950">
                Brand Identity{' '}
                <span className="font-brand-cursive text-2xl text-burgundy-700">Studio</span>
              </h2>
              <p className="text-xs text-zinc-500">
                Craft, edit, and save complete brand dossiers &amp; guidelines
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-zinc-700">Project Title</label>
              <input
                type="text"
                value={form.project_name}
                onChange={(e) => setForm({ ...form, project_name: e.target.value })}
                placeholder="e.g., Maison Royale Launch"
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">Business Name *</label>
              <input
                type="text"
                required
                value={form.business_name}
                onChange={(e) => setForm({ ...form, business_name: e.target.value })}
                placeholder="e.g., Velvet Aurelia"
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">
              Business Description *
            </label>
            <textarea
              rows={3}
              required
              value={form.business_description}
              onChange={(e) => setForm({ ...form, business_description: e.target.value })}
              placeholder="Describe your product, value proposition, and craft..."
              className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-zinc-700">Industry *</label>
              <select
                value={form.industry}
                onChange={(e) => setForm({ ...form, industry: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              >
                {INDUSTRIES.map((ind) => (
                  <option key={ind} value={ind}>
                    {ind}
                  </option>
                ))}
              </select>
            </div>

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
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-zinc-700">Target Audience *</label>
              <input
                type="text"
                required
                value={form.target_audience}
                onChange={(e) => setForm({ ...form, target_audience: e.target.value })}
                placeholder="e.g., Luxury eco-conscious buyers aged 25-45"
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              />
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

          {/* Palette & Typography Controls */}
          <div className="space-y-3 rounded-2xl border border-zinc-200 bg-zinc-50/70 p-4">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold text-zinc-800">
                <Palette className="h-3.5 w-3.5 text-burgundy-700" />
                Brand Colors
              </span>
              <button
                type="button"
                onClick={() =>
                  setDraft((prev) => ({
                    ...prev,
                    colors: [
                      ...prev.colors,
                      { color_name: 'Custom Accent', hex_code: '#8E244D', color_type: 'accent' },
                    ],
                  }))
                }
                className="inline-flex items-center gap-1 text-[11px] font-semibold text-burgundy-700 hover:underline"
              >
                <Plus className="h-3 w-3" /> Add Swatch
              </button>
            </div>

            <div className="space-y-2">
              {draft.colors.map((c, idx) => (
                <div key={idx} className="grid grid-cols-12 items-center gap-2">
                  <input
                    type="color"
                    value={c.hex_code}
                    onChange={(e) => updateColor(idx, 'hex_code', e.target.value.toUpperCase())}
                    className="col-span-2 h-8 w-full cursor-pointer rounded border border-zinc-300 bg-white"
                  />
                  <input
                    type="text"
                    value={c.color_name}
                    onChange={(e) => updateColor(idx, 'color_name', e.target.value)}
                    placeholder="Color name"
                    className="col-span-6 rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs outline-none focus:border-burgundy-600"
                  />
                  <select
                    value={c.color_type}
                    onChange={(e) => updateColor(idx, 'color_type', e.target.value)}
                    className="col-span-4 rounded-lg border border-zinc-200 bg-white px-2 py-1.5 text-xs outline-none"
                  >
                    <option value="primary">Primary</option>
                    <option value="secondary">Secondary</option>
                    <option value="accent">Accent</option>
                  </select>
                </div>
              ))}
            </div>

            <div className="border-t border-zinc-200 pt-3">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold text-zinc-800">
                <Type className="h-3.5 w-3.5 text-burgundy-700" />
                Brand Typography
              </span>
              <div className="mt-2 space-y-2">
                {draft.fonts.map((f, idx) => (
                  <div key={idx} className="grid grid-cols-12 gap-2">
                    <input
                      type="text"
                      value={f.font_name}
                      onChange={(e) => updateFont(idx, 'font_name', e.target.value)}
                      placeholder="Font family"
                      className="col-span-6 rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs outline-none focus:border-burgundy-600"
                    />
                    <select
                      value={f.font_type}
                      onChange={(e) => updateFont(idx, 'font_type', e.target.value)}
                      className="col-span-3 rounded-lg border border-zinc-200 bg-white px-2 py-1.5 text-xs outline-none"
                    >
                      <option value="serif">Serif</option>
                      <option value="sans-serif">Sans</option>
                      <option value="cursive">Script</option>
                      <option value="display">Display</option>
                    </select>
                    <select
                      value={f.usage_type}
                      onChange={(e) => updateFont(idx, 'usage_type', e.target.value)}
                      className="col-span-3 rounded-lg border border-zinc-200 bg-white px-2 py-1.5 text-xs outline-none"
                    >
                      <option value="heading">Heading</option>
                      <option value="body">Body</option>
                      <option value="accent">Accent</option>
                    </select>
                  </div>
                ))}
              </div>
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
                Generating Identity...
              </>
            ) : (
              <>
                <Wand2 className="h-4 w-4 text-gold-400" />
                Generate Brand Identity
              </>
            )}
          </button>
        </form>

        {/* Editable Brand Dossier & History */}
        <div className="space-y-5 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-100 pb-4">
            <div>
              <h3 className="font-bodoni-bold text-xl text-zinc-950">
                Brand Dossier &amp; Guidelines
              </h3>
              <p className="text-xs text-zinc-500">
                Edit any field directly and save to your brand workspace
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => handleGenerate()}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs font-semibold text-zinc-800 transition hover:border-burgundy-300 hover:bg-burgundy-50 disabled:opacity-60"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
                Regenerate
              </button>

              <button
                type="button"
                onClick={handleSaveBrandProfile}
                disabled={saving || !hasEditableContent}
                className="inline-flex items-center gap-1.5 rounded-xl bg-gold-500 px-4 py-2 text-xs font-bold text-zinc-950 shadow-xs transition hover:brightness-105 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {saving ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Save className="h-3.5 w-3.5" />
                )}
                {editingIdentityId ? 'Update Saved Profile' : 'Save Brand Profile'}
              </button>
            </div>
          </div>

          {(loading || loadingDossier) && (
            <div className="flex flex-col items-center justify-center py-14 text-center">
              <Loader2 className="h-8 w-8 animate-spin text-burgundy-700" />
              <p className="mt-3 text-sm font-semibold text-zinc-800">
                {loading ? 'Crafting brand identity...' : 'Loading saved brand dossier...'}
              </p>
            </div>
          )}

          {!loading && !loadingDossier && !hasEditableContent && (
            <div className="flex flex-col items-center justify-center py-14 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-burgundy-50 text-burgundy-700">
                <Sparkles className="h-7 w-7" />
              </div>
              <p className="mt-4 font-bodoni-bold text-lg text-zinc-900">
                Ready to Craft Your Brand Identity
              </p>
              <p className="mt-1 max-w-md text-xs text-zinc-500">
                Select a saved workspace above or fill in your business profile and click Generate Brand Identity.
              </p>
            </div>
          )}

          {!loading && !loadingDossier && hasEditableContent && (
            <div className="space-y-4">
              {selectedProjectId && (
                <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Linked to {savedDossier?.project?.project_name || `Project #${selectedProjectId}`}
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold tracking-wider text-burgundy-700 uppercase">
                  Brand Name Suggestions (comma-separated)
                </label>
                <input
                  type="text"
                  value={draft.brand_names.join(', ')}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      brand_names: e.target.value
                        .split(',')
                        .map((s) => s.trim())
                        .filter(Boolean),
                    })
                  }
                  className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm font-medium text-zinc-900 outline-none focus:border-burgundy-600 focus:bg-white"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold tracking-wider text-burgundy-700 uppercase">
                    Slogans (one per line)
                  </label>
                  <textarea
                    rows={3}
                    value={draft.slogans.join('\n')}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        slogans: e.target.value.split('\n').filter((s) => s.trim()),
                      })
                    }
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-[#fcfafb] px-3 py-2 text-xs text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold tracking-wider text-burgundy-700 uppercase">
                    Taglines (one per line)
                  </label>
                  <textarea
                    rows={3}
                    value={draft.taglines.join('\n')}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        taglines: e.target.value.split('\n').filter((s) => s.trim()),
                      })
                    }
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-[#fcfafb] px-3 py-2 text-xs text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div>
                  <label className="block font-bodoni-bold text-sm text-burgundy-900">Mission</label>
                  <textarea
                    rows={3}
                    value={draft.mission}
                    onChange={(e) => setDraft({ ...draft, mission: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-burgundy-200 bg-burgundy-50/30 p-3 text-xs leading-relaxed text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                </div>
                <div>
                  <label className="block font-bodoni-bold text-sm text-zinc-950">Vision</label>
                  <textarea
                    rows={3}
                    value={draft.vision}
                    onChange={(e) => setDraft({ ...draft, vision: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-gold-300 bg-gold-50/40 p-3 text-xs leading-relaxed text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                </div>
              </div>

              <div>
                <label className="block font-bodoni-bold text-sm text-zinc-900">Brand Story</label>
                <textarea
                  rows={2}
                  value={draft.brand_story}
                  onChange={(e) => setDraft({ ...draft, brand_story: e.target.value })}
                  placeholder="Share the founder craft and narrative behind your brand..."
                  className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3 text-xs leading-relaxed text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div>
                  <label className="block font-bodoni-bold text-sm text-zinc-900">
                    Brand Personality
                  </label>
                  <textarea
                    rows={2}
                    value={draft.brand_personality}
                    onChange={(e) => setDraft({ ...draft, brand_personality: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 p-3 text-xs text-zinc-700 outline-none focus:border-burgundy-600"
                  />
                </div>
                <div>
                  <label className="block font-bodoni-bold text-sm text-zinc-900">
                    Brand Positioning
                  </label>
                  <textarea
                    rows={2}
                    value={draft.brand_positioning}
                    onChange={(e) => setDraft({ ...draft, brand_positioning: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 p-3 text-xs text-zinc-700 outline-none focus:border-burgundy-600"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-zinc-700">Brand Voice</label>
                  <input
                    type="text"
                    value={draft.brand_voice}
                    onChange={(e) => setDraft({ ...draft, brand_voice: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs outline-none focus:border-burgundy-600"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-700">Communication Tone</label>
                  <input
                    type="text"
                    value={draft.tone}
                    onChange={(e) => setDraft({ ...draft, tone: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs outline-none focus:border-burgundy-600"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-700">
                  Design &amp; Brand Guidelines Notes
                </label>
                <textarea
                  rows={2}
                  value={draft.guidelines_notes}
                  onChange={(e) => setDraft({ ...draft, guidelines_notes: e.target.value })}
                  placeholder="Logo usage margins, packaging rules, photography lighting..."
                  className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 p-3 text-xs outline-none focus:border-burgundy-600"
                />
              </div>

              {draft.marketing_suggestions?.length > 0 && (
                <div className="rounded-2xl border border-zinc-200 bg-zinc-50/60 p-4">
                  <p className="font-bodoni-bold text-sm text-zinc-900">Marketing Suggestions</p>
                  <ul className="mt-2 space-y-1 text-xs text-zinc-700">
                    {draft.marketing_suggestions.map((tip) => (
                      <li key={tip}>• {tip}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}

          {/* Saved Identity Revisions List */}
          {savedDossier?.identities?.length > 0 && (
            <div className="border-t border-zinc-100 pt-4">
              <p className="mb-2.5 text-xs font-bold tracking-wider text-zinc-700 uppercase">
                Saved Identity Versions ({savedDossier.identities.length})
              </p>
              <div className="space-y-2">
                {savedDossier.identities.map((item) => (
                  <div
                    key={item.identity_id}
                    className={`flex items-center justify-between gap-3 rounded-xl border px-3.5 py-2.5 text-xs ${
                      editingIdentityId === item.identity_id
                        ? 'border-gold-400 bg-gold-50/50'
                        : 'border-zinc-200 bg-zinc-50/60'
                    }`}
                  >
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-zinc-900">
                        {item.brand_names?.[0] || savedDossier.project.business_name} ·{' '}
                        <span className="text-zinc-500">
                          {item.tagline || item.mission.slice(0, 60)}
                        </span>
                      </p>
                      <p className="text-[11px] text-zinc-400">
                        {new Date(item.generated_at).toLocaleString()} ({item.language.toUpperCase()})
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => hydrateDraftFromDossier(savedDossier, item)}
                        className="inline-flex items-center gap-1 rounded-lg border border-zinc-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-zinc-800 hover:border-burgundy-300"
                      >
                        <PencilLine className="h-3 w-3" /> Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteIdentity(item.identity_id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-burgundy-200 bg-burgundy-50 px-2.5 py-1 text-[11px] font-semibold text-burgundy-800 hover:bg-burgundy-100"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
