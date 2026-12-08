import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Crown, Eye, EyeOff, Loader2, AlertCircle, CheckCircle2, ArrowRight } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { getApiErrorMessage, requestPasswordReset, resetUserPassword } from '../services/api'

export default function LoginPage() {
  const [mode, setMode] = useState('login') // 'login' | 'register' | 'forgot'
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  const [loginForm, setLoginForm] = useState({ email: '', password: '' })
  const [regForm, setRegForm] = useState({
    name: '',
    email: '',
    password: '',
    business_role: 'Founder',
    preferred_language: 'en',
  })
  const [forgotForm, setForgotForm] = useState({
    email: '',
    reset_token: '',
    new_password: '',
    tokenRequested: false,
  })

  const { login, register } = useAuth()
  const navigate = useNavigate()

  const switchMode = (nextMode) => {
    setMode(nextMode)
    setError('')
    setSuccessMsg('')
    setShowPassword(false)
  }

  const handleLogin = async (e) => {
    e.preventDefault()
    if (!loginForm.email.includes('@') || !loginForm.password) {
      setError('Enter a valid email address and password.')
      return
    }
    setSubmitting(true)
    setError('')
    try {
      await login(loginForm.email.trim(), loginForm.password)
      toast.success('Welcome back to BrandCraft!')
      navigate('/', { replace: true })
    } catch (err) {
      const msg = getApiErrorMessage(err, 'Invalid email or password.')
      setError(msg)
      toast.error(msg)
    } finally {
      setSubmitting(false)
    }
  }

  const handleRegister = async (e) => {
    e.preventDefault()
    if (regForm.name.trim().length < 2) {
      setError('Name must be at least 2 characters.')
      return
    }
    if (!regForm.email.includes('@')) {
      setError('Enter a valid email address.')
      return
    }
    if (regForm.password.length < 6) {
      setError('Password must be at least 6 characters.')
      return
    }

    setSubmitting(true)
    setError('')
    try {
      await register({
        name: regForm.name.trim(),
        email: regForm.email.trim(),
        password: regForm.password,
        business_role: regForm.business_role.trim() || 'Founder',
        preferred_language: regForm.preferred_language,
      })
      toast.success('Account created! Welcome to BrandCraft.')
      navigate('/', { replace: true })
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setSubmitting(false)
    }
  }

  const handleRequestReset = async (e) => {
    e.preventDefault()
    if (!forgotForm.email.includes('@')) {
      setError('Enter your registered email address.')
      return
    }
    setSubmitting(true)
    setError('')
    setSuccessMsg('')
    try {
      const res = await requestPasswordReset(forgotForm.email.trim())
      setForgotForm((prev) => ({
        ...prev,
        tokenRequested: true,
        reset_token: res.reset_token || '',
      }))
      setSuccessMsg(
        res.reset_token
          ? `Reset token issued (valid ${res.expires_in_minutes} mins). Confirm your new password below.`
          : res.message,
      )
    } catch (err) {
      setError(getApiErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  const handleConfirmReset = async (e) => {
    e.preventDefault()
    if (forgotForm.new_password.length < 6) {
      setError('New password must be at least 6 characters.')
      return
    }
    setSubmitting(true)
    setError('')
    try {
      const res = await resetUserPassword({
        email: forgotForm.email.trim(),
        reset_token: forgotForm.reset_token.trim(),
        new_password: forgotForm.new_password,
      })
      toast.success(res.message)
      setLoginForm({ email: forgotForm.email.trim(), password: '' })
      switchMode('login')
      setSuccessMsg('Password updated. Please sign in with your new password.')
    } catch (err) {
      setError(getApiErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-[#0b0a0d] via-[#260711] to-[#420a1b] px-4 py-10">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-3xl border border-gold-500/35 bg-white shadow-2xl md:grid-cols-12">
        {/* Left Editorial Brand Panel */}
        <div className="flex flex-col justify-between bg-gradient-to-b from-[#0b0a0d] via-[#2b0813] to-[#420a1b] p-8 text-white md:col-span-5">
          <div>
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-gold-400/50 bg-burgundy-800/80 shadow-lg">
                <Crown className="h-5 w-5 text-gold-400" />
              </div>
              <div className="flex items-baseline gap-1">
                <span className="font-bodoni-bold text-2xl text-white">Brand</span>
                <span className="font-brand-cursive text-3xl text-gold-400">Craft</span>
              </div>
            </div>

            <h1 className="mt-8 font-bodoni-bold text-3xl leading-snug text-white">
              Generative AI{' '}
              <span className="font-brand-cursive text-4xl text-gold-300">Branding</span>{' '}
              Atelier
            </h1>
            <p className="mt-3 text-xs leading-relaxed text-zinc-300">
              Sign in to manage your saved brand identities, Stability AI visuals, packaging
              designs, website copy, and reputation audits securely.
            </p>
          </div>

          <div className="mt-8 rounded-2xl border border-gold-400/25 bg-black/40 p-4 text-[11px] text-zinc-300">
            Protected workspace with bcrypt password hashing, JWT authentication, and private
            project isolation.
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="p-8 md:col-span-7">
          {/* Tabs */}
          <div className="flex gap-2 border-b border-zinc-100 pb-4">
            <button
              type="button"
              onClick={() => switchMode('login')}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                mode === 'login'
                  ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                  : 'text-zinc-600 hover:bg-burgundy-50'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => switchMode('register')}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                mode === 'register'
                  ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-200'
                  : 'text-zinc-600 hover:bg-burgundy-50'
              }`}
            >
              Create Account
            </button>
            <button
              type="button"
              onClick={() => switchMode('forgot')}
              className={`ml-auto rounded-xl px-3 py-2 text-xs font-medium transition ${
                mode === 'forgot'
                  ? 'bg-burgundy-50 text-burgundy-800'
                  : 'text-zinc-500 hover:text-burgundy-800'
              }`}
            >
              Forgot Password?
            </button>
          </div>

          {error && (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2 rounded-xl border border-burgundy-200 bg-burgundy-50 px-3.5 py-2.5 text-xs text-burgundy-900"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
              <span>{error}</span>
            </div>
          )}

          {successMsg && (
            <div className="mt-4 flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs text-emerald-900">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <span>{successMsg}</span>
            </div>
          )}

          {mode === 'login' && (
            <form onSubmit={handleLogin} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-zinc-700">Email Address</label>
                <input
                  type="email"
                  required
                  value={loginForm.email}
                  onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}
                  placeholder="you@brandstudio.com"
                  className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-700">Password</label>
                <div className="relative mt-1.5">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={loginForm.password}
                    onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                    placeholder="Enter your password"
                    className="w-full rounded-xl border border-zinc-200 bg-zinc-50 py-2.5 pr-10 pl-3.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute top-1/2 right-3 -translate-y-1/2 text-zinc-400 hover:text-burgundy-700"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 via-burgundy-700 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 shadow-md transition hover:brightness-110 disabled:opacity-60"
              >
                {submitting ? (
                  <Loader2 className="h-4 w-4 animate-spin text-gold-400" />
                ) : (
                  <ArrowRight className="h-4 w-4 text-gold-400" />
                )}
                Sign In to Dashboard
              </button>
            </form>
          )}

          {mode === 'register' && (
            <form onSubmit={handleRegister} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-zinc-700">Full Name</label>
                <input
                  type="text"
                  required
                  value={regForm.name}
                  onChange={(e) => setRegForm({ ...regForm, name: e.target.value })}
                  placeholder="Aarav Sharma"
                  className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-700">Email Address</label>
                <input
                  type="email"
                  required
                  value={regForm.email}
                  onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                  placeholder="you@brandstudio.com"
                  className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-700">
                  Password (min 6 chars)
                </label>
                <div className="relative mt-1.5">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={6}
                    value={regForm.password}
                    onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                    placeholder="Create a strong password"
                    className="w-full rounded-xl border border-zinc-200 bg-zinc-50 py-2.5 pr-10 pl-3.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute top-1/2 right-3 -translate-y-1/2 text-zinc-400 hover:text-burgundy-700"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-zinc-700">Role</label>
                  <input
                    type="text"
                    value={regForm.business_role}
                    onChange={(e) => setRegForm({ ...regForm, business_role: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-burgundy-600"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-700">Language</label>
                  <select
                    value={regForm.preferred_language}
                    onChange={(e) =>
                      setRegForm({ ...regForm, preferred_language: e.target.value })
                    }
                    className="mt-1.5 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-burgundy-600"
                  >
                    <option value="en">English (en)</option>
                    <option value="te">Telugu (te)</option>
                    <option value="hi">Hindi (hi)</option>
                  </select>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 via-burgundy-700 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 shadow-md transition hover:brightness-110 disabled:opacity-60"
              >
                {submitting && <Loader2 className="h-4 w-4 animate-spin text-gold-400" />}
                Create Account &amp; Enter Studio
              </button>
            </form>
          )}

          {mode === 'forgot' && (
            <div className="mt-6 space-y-4">
              {!forgotForm.tokenRequested ? (
                <form onSubmit={handleRequestReset} className="space-y-4">
                  <p className="text-xs text-zinc-600">
                    Enter your account email to generate a single-use password reset token.
                  </p>
                  <input
                    type="email"
                    required
                    value={forgotForm.email}
                    onChange={(e) => setForgotForm({ ...forgotForm, email: e.target.value })}
                    placeholder="you@brandstudio.com"
                    className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm outline-none focus:border-burgundy-600"
                  />
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
                  >
                    {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                    Request Reset Token
                  </button>
                </form>
              ) : (
                <form onSubmit={handleConfirmReset} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-zinc-700">Reset Token</label>
                    <input
                      type="text"
                      required
                      value={forgotForm.reset_token}
                      onChange={(e) =>
                        setForgotForm({ ...forgotForm, reset_token: e.target.value })
                      }
                      className="mt-1 w-full rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2 text-sm font-mono outline-none focus:border-burgundy-600"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-zinc-700">
                      New Password (min 6 chars)
                    </label>
                    <div className="relative mt-1">
                      <input
                        type={showPassword ? 'text' : 'password'}
                        required
                        minLength={6}
                        value={forgotForm.new_password}
                        onChange={(e) =>
                          setForgotForm({ ...forgotForm, new_password: e.target.value })
                        }
                        className="w-full rounded-xl border border-zinc-200 bg-zinc-50 py-2.5 pr-10 pl-3.5 text-sm outline-none focus:border-burgundy-600"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword((prev) => !prev)}
                        className="absolute top-1/2 right-3 -translate-y-1/2 text-zinc-400"
                      >
                        {showPassword ? (
                          <EyeOff className="h-4 w-4" />
                        ) : (
                          <Eye className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-3 text-sm font-semibold text-gold-200 disabled:opacity-60"
                  >
                    {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                    Confirm Password Reset
                  </button>
                </form>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
