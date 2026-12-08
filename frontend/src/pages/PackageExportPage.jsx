import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { Download, FileText, Loader2, AlertCircle, CheckCircle2, Archive } from 'lucide-react'
import {
  downloadBrandPackagePdf,
  downloadBrandPackageZip,
  getApiErrorMessage,
  getProjectDetail,
  listProjects,
} from '../services/api'

export default function PackageExportPage() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [projectDetail, setProjectDetail] = useState(null)
  const [loadingProjects, setLoadingProjects] = useState(true)
  const [downloading, setDownloading] = useState('') // '' | 'pdf' | 'zip'
  const [error, setError] = useState('')
  const [lastDownload, setLastDownload] = useState('')

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (!active) return
        setProjects(data)
        if (data.length > 0) {
          const firstId = String(data[0].id)
          setSelectedProjectId(firstId)
          getProjectDetail(firstId)
            .then((detail) => {
              if (active) setProjectDetail(detail)
            })
            .catch(() => {})
        }
      })
      .catch((err) => {
        if (active) setError(getApiErrorMessage(err))
      })
      .finally(() => {
        if (active) setLoadingProjects(false)
      })
    return () => {
      active = false
    }
  }, [])

  const handleSelectProject = async (projectId) => {
    setSelectedProjectId(projectId)
    setLastDownload('')
    setError('')
    if (!projectId) {
      setProjectDetail(null)
      return
    }
    try {
      const detail = await getProjectDetail(projectId)
      setProjectDetail(detail)
    } catch (err) {
      setError(getApiErrorMessage(err))
    }
  }

  const triggerFileDownload = (blob, filename) => {
    const url = window.URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = filename
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.URL.revokeObjectURL(url)
  }

  const handleDownloadPdf = async () => {
    if (!selectedProjectId) {
      toast.error('Please select a project to export.')
      return
    }

    setDownloading('pdf')
    setError('')
    try {
      const { blob, filename } = await downloadBrandPackagePdf(selectedProjectId)
      triggerFileDownload(blob, filename)
      setLastDownload(filename)
      toast.success(`Downloaded ${filename}`)
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setDownloading('')
    }
  }

  const handleDownloadZip = async () => {
    if (!selectedProjectId) {
      toast.error('Please select a project to export.')
      return
    }

    setDownloading('zip')
    setError('')
    try {
      const { blob, filename } = await downloadBrandPackageZip(selectedProjectId)
      triggerFileDownload(blob, filename)
      setLastDownload(filename)
      toast.success(`Downloaded ${filename}`)
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setDownloading('')
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="rounded-3xl border border-burgundy-200/80 bg-white p-6 shadow-xs sm:p-8">
        <div className="flex items-center gap-3 border-b border-zinc-100 pb-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-burgundy-800 to-zinc-950 text-gold-400">
            <FileText className="h-6 w-6" />
          </div>
          <div>
            <h2 className="font-bodoni-bold text-2xl text-zinc-950">
              Brand Package{' '}
              <span className="font-brand-cursive text-3xl text-burgundy-700">Dossier</span>
            </h2>
            <p className="text-xs text-zinc-500">
              Export business profile, brand identity, content, colors &amp; assets via ReportLab
            </p>
          </div>
        </div>

        <div className="mt-6 space-y-5">
          <div>
            <label className="block text-xs font-semibold text-zinc-700">
              Select Branding Project
            </label>
            {loadingProjects ? (
              <div className="mt-2 flex items-center gap-2 text-xs text-zinc-500">
                <Loader2 className="h-4 w-4 animate-spin text-burgundy-700" />
                Loading projects...
              </div>
            ) : (
              <select
                value={selectedProjectId}
                onChange={(e) => handleSelectProject(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
              >
                {projects.length === 0 && <option value="">No projects available</option>}
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.project_name} — {p.business_name} ({p.industry})
                  </option>
                ))}
              </select>
            )}
          </div>

          {projectDetail && (
            <div className="grid grid-cols-1 gap-3 rounded-2xl border border-gold-300/60 bg-[#fcfafb] p-4 sm:grid-cols-3">
              <div>
                <p className="text-[11px] font-semibold text-zinc-500 uppercase">Brand Identities</p>
                <p className="mt-1 font-bodoni-bold text-2xl text-burgundy-800">
                  {projectDetail.brand_identities?.length || 0}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-semibold text-zinc-500 uppercase">Saved Content</p>
                <p className="mt-1 font-bodoni-bold text-2xl text-burgundy-800">
                  {projectDetail.generated_contents?.length || 0}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-semibold text-zinc-500 uppercase">Visual Assets</p>
                <p className="mt-1 font-bodoni-bold text-2xl text-burgundy-800">
                  {projectDetail.generated_assets?.length || 0}
                </p>
              </div>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-xl border border-burgundy-200 bg-burgundy-50 px-4 py-3 text-xs text-burgundy-900"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
              <span>{error}</span>
            </div>
          )}

          {lastDownload && (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
              <span>Exported successfully: {lastDownload}</span>
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={Boolean(downloading) || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 via-burgundy-700 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 shadow-md transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {downloading === 'pdf' ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin text-gold-400" />
                  Generating PDF...
                </>
              ) : (
                <>
                  <Download className="h-4 w-4 text-gold-400" />
                  Download Branding PDF
                </>
              )}
            </button>

            <button
              type="button"
              onClick={handleDownloadZip}
              disabled={Boolean(downloading) || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-gold-500/70 bg-gradient-to-r from-gold-400 to-gold-500 px-5 py-3 text-sm font-bold text-zinc-950 shadow-md transition hover:brightness-105 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {downloading === 'zip' ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin text-zinc-950" />
                  Bundling ZIP...
                </>
              ) : (
                <>
                  <Archive className="h-4 w-4 text-zinc-950" />
                  Download Full Kit (.ZIP)
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
