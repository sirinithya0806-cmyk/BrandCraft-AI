import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import {
  FolderKanban,
  Plus,
  Pencil,
  Trash2,
  Eye,
  Loader2,
  AlertCircle,
  X,
} from 'lucide-react'
import {
  createProject,
  deleteProject,
  getApiErrorMessage,
  getAssetImageUrl,
  getProjectDetail,
  listProjects,
  updateProject,
} from '../services/api'

const INITIAL_FORM = {
  project_name: '',
  business_name: '',
  business_description: '',
  industry: '',
  target_audience: '',
  brand_style: 'Luxury',
}

const BRAND_STYLES = [
  'Luxury',
  'Modern',
  'Minimalistic',
  'Vintage',
  'Professional',
  'Creative',
]

export default function ProjectsPage() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [formOpen, setFormOpen] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(INITIAL_FORM)
  const [submitting, setSubmitting] = useState(false)

  const [detailLoading, setDetailLoading] = useState(false)
  const [selectedDetail, setSelectedDetail] = useState(null)
  const [deletingId, setDeletingId] = useState(null)

  const fetchProjects = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await listProjects()
      setProjects(data)
    } catch (err) {
      setError(getApiErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (active) {
          setProjects(data)
          setError('')
        }
      })
      .catch((err) => {
        if (active) setError(getApiErrorMessage(err))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const openCreateModal = () => {
    setEditingId(null)
    setForm(INITIAL_FORM)
    setFormOpen(true)
  }

  const openEditModal = (project) => {
    setEditingId(project.id)
    setForm({
      project_name: project.project_name,
      business_name: project.business_name,
      business_description: project.business_description,
      industry: project.industry,
      target_audience: project.target_audience,
      brand_style: project.brand_style,
    })
    setFormOpen(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (form.project_name.trim().length < 2 || form.business_name.trim().length < 2) {
      toast.error('Project name and business name must be at least 2 characters.')
      return
    }
    if (form.business_description.trim().length < 10) {
      toast.error('Business description must be at least 10 characters.')
      return
    }

    setSubmitting(true)
    try {
      const payload = {
        project_name: form.project_name.trim(),
        business_name: form.business_name.trim(),
        business_description: form.business_description.trim(),
        industry: form.industry.trim(),
        target_audience: form.target_audience.trim(),
        brand_style: form.brand_style.trim(),
      }
      if (editingId) {
        await updateProject(editingId, payload)
        toast.success('Project updated!')
      } else {
        await createProject(payload)
        toast.success('Project created!')
      }
      setFormOpen(false)
      await fetchProjects()
      if (selectedDetail?.id === editingId) {
        const refreshed = await getProjectDetail(editingId)
        setSelectedDetail(refreshed)
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  const handleViewDetails = async (projectId) => {
    setDetailLoading(true)
    try {
      const detail = await getProjectDetail(projectId)
      setSelectedDetail(detail)
    } catch (err) {
      toast.error(getApiErrorMessage(err))
    } finally {
      setDetailLoading(false)
    }
  }

  const handleDelete = async (projectId) => {
    setDeletingId(projectId)
    try {
      await deleteProject(projectId)
      toast.success('Project deleted.')
      setProjects((prev) => prev.filter((p) => p.id !== projectId))
      if (selectedDetail?.id === projectId) {
        setSelectedDetail(null)
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err))
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 rounded-3xl border border-burgundy-200/80 bg-white p-5 shadow-xs sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-burgundy-800 to-zinc-950 text-gold-400">
            <FolderKanban className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-bodoni-bold text-xl text-zinc-950">
              Brand{' '}
              <span className="font-brand-cursive text-2xl text-burgundy-700">Projects</span>
            </h2>
            <p className="text-xs text-zinc-500">
              Create, edit, inspect history, and manage your SQLite branding profiles
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex w-fit items-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-4 py-2.5 text-xs font-semibold text-gold-200 shadow-sm transition hover:brightness-110"
        >
          <Plus className="h-4 w-4 text-gold-400" />
          New Branding Project
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-2xl border border-burgundy-200 bg-burgundy-50 px-4 py-3 text-xs text-burgundy-900"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
          <span>{error}</span>
        </div>
      )}

      {/* Create / Edit Form Card */}
      {formOpen && (
        <form
          onSubmit={handleSubmit}
          className="space-y-4 rounded-3xl border border-gold-400/70 bg-white p-6 shadow-md"
        >
          <div className="flex items-center justify-between border-b border-zinc-100 pb-3">
            <h3 className="font-bodoni-bold text-lg text-zinc-950">
              {editingId ? 'Edit Branding Project' : 'Create New Branding Project'}
            </h3>
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="rounded-lg p-1 text-zinc-500 hover:bg-zinc-100"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-zinc-700">Project Name *</label>
              <input
                type="text"
                required
                value={form.project_name}
                onChange={(e) => setForm({ ...form, project_name: e.target.value })}
                placeholder="e.g., Q4 Brand Launch"
                className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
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
                className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">Industry *</label>
              <input
                type="text"
                required
                value={form.industry}
                onChange={(e) => setForm({ ...form, industry: e.target.value })}
                placeholder="e.g., Luxury Skincare"
                className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">Brand Style *</label>
              <select
                value={form.brand_style}
                onChange={(e) => setForm({ ...form, brand_style: e.target.value })}
                className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              >
                {BRAND_STYLES.map((style) => (
                  <option key={style} value={style}>
                    {style}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">Target Audience *</label>
            <input
              type="text"
              required
              value={form.target_audience}
              onChange={(e) => setForm({ ...form, target_audience: e.target.value })}
              placeholder="e.g., Design-conscious consumers aged 25-45"
              className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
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
              placeholder="Describe the brand story, offering, and value..."
              className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="rounded-xl border border-zinc-200 px-4 py-2 text-xs font-semibold text-zinc-700 hover:bg-zinc-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-2 text-xs font-semibold text-gold-200 disabled:opacity-60"
            >
              {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              {editingId ? 'Save Changes' : 'Create Project'}
            </button>
          </div>
        </form>
      )}

      {/* Projects Grid + Details Inspector */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-3xl border border-zinc-200/80 bg-white p-6 shadow-xs lg:col-span-5">
          <h3 className="font-bodoni-bold text-lg text-zinc-950">Saved Projects</h3>

          {loading ? (
            <div className="flex items-center gap-2 py-12 text-xs text-zinc-500">
              <Loader2 className="h-4 w-4 animate-spin text-burgundy-700" />
              Loading projects...
            </div>
          ) : projects.length === 0 ? (
            <div className="py-12 text-center text-xs text-zinc-500">
              No projects found. Click <strong>New Branding Project</strong> to create one.
            </div>
          ) : (
            <div className="mt-4 space-y-3">
              {projects.map((p) => (
                <div
                  key={p.id}
                  className={`rounded-2xl border p-4 transition ${
                    selectedDetail?.id === p.id
                      ? 'border-gold-400 bg-burgundy-50/40'
                      : 'border-zinc-200 bg-[#fcfafb]'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-bodoni-bold text-base text-zinc-950">{p.business_name}</p>
                      <p className="text-xs text-zinc-500">
                        {p.project_name} · {p.industry}
                      </p>
                    </div>
                    <span className="rounded-full bg-burgundy-100 px-2.5 py-0.5 text-[11px] font-semibold text-burgundy-800">
                      {p.brand_style}
                    </span>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleViewDetails(p.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-800 hover:border-burgundy-300"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      Details
                    </button>
                    <button
                      type="button"
                      onClick={() => openEditModal(p)}
                      className="inline-flex items-center gap-1 rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-800 hover:border-gold-400"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(p.id)}
                      disabled={deletingId === p.id}
                      className="inline-flex items-center gap-1 rounded-lg border border-burgundy-200 bg-burgundy-50 px-2.5 py-1.5 text-xs font-medium text-burgundy-800 hover:bg-burgundy-100 disabled:opacity-50"
                    >
                      {deletingId === p.id ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Trash2 className="h-3.5 w-3.5" />
                      )}
                      Delete
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Project Details */}
        <div className="rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
          {detailLoading ? (
            <div className="flex items-center justify-center gap-2 py-16 text-sm text-zinc-500">
              <Loader2 className="h-5 w-5 animate-spin text-burgundy-700" />
              Loading project details...
            </div>
          ) : !selectedDetail ? (
            <div className="py-16 text-center text-xs text-zinc-500">
              Select <strong>Details</strong> on any project to inspect its saved brand
              identities, marketing content, visual assets, and uploaded documents.
            </div>
          ) : (
            <div className="space-y-5">
              <div className="border-b border-zinc-100 pb-4">
                <h3 className="font-bodoni-bold text-2xl text-zinc-950">
                  {selectedDetail.business_name}
                </h3>
                <p className="mt-1 text-xs text-zinc-600">{selectedDetail.business_description}</p>
                <p className="mt-2 text-xs text-burgundy-800">
                  <strong>Audience:</strong> {selectedDetail.target_audience} ·{' '}
                  <strong>Style:</strong> {selectedDetail.brand_style}
                </p>
              </div>

              <div>
                <h4 className="font-bodoni-bold text-base text-burgundy-900">
                  Brand Identities ({selectedDetail.brand_identities?.length || 0})
                </h4>
                {selectedDetail.brand_identities?.length === 0 ? (
                  <p className="mt-1 text-xs text-zinc-500">No brand identities saved yet.</p>
                ) : (
                  <div className="mt-2 space-y-2">
                    {selectedDetail.brand_identities.map((idItem) => (
                      <div
                        key={idItem.id}
                        className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3 text-xs"
                      >
                        <p>
                          <strong>Names:</strong> {idItem.brand_names?.join(', ')}
                        </p>
                        <p className="mt-1">
                          <strong>Mission:</strong> {idItem.mission}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h4 className="font-bodoni-bold text-base text-burgundy-900">
                  Generated Content ({selectedDetail.generated_contents?.length || 0})
                </h4>
                {selectedDetail.generated_contents?.length === 0 ? (
                  <p className="mt-1 text-xs text-zinc-500">No marketing content saved yet.</p>
                ) : (
                  <div className="mt-2 space-y-2">
                    {selectedDetail.generated_contents.map((c) => (
                      <div
                        key={c.id}
                        className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3 text-xs"
                      >
                        <p className="font-semibold text-burgundy-800">
                          {c.content_type} ({c.tone})
                        </p>
                        <p className="mt-1 whitespace-pre-wrap text-zinc-700">{c.generated_text}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h4 className="font-bodoni-bold text-base text-burgundy-900">
                  Visual Assets ({selectedDetail.generated_assets?.length || 0})
                </h4>
                {selectedDetail.generated_assets?.length === 0 ? (
                  <p className="mt-1 text-xs text-zinc-500">No visual assets saved yet.</p>
                ) : (
                  <div className="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {selectedDetail.generated_assets.map((asset) => (
                      <div
                        key={asset.id}
                        className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3 text-xs"
                      >
                        {asset.image_url && (
                          <img
                            src={getAssetImageUrl(asset.image_url)}
                            alt={asset.asset_type}
                            className="mb-2 h-36 w-full rounded-lg bg-zinc-950 object-contain"
                          />
                        )}
                        <p className="font-semibold text-zinc-900">{asset.asset_type}</p>
                        <p className="mt-0.5 line-clamp-2 text-zinc-500">{asset.prompt}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
