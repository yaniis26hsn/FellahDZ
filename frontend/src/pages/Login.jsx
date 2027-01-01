import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import Alert from '../components/Alert'
import { useAuthStore } from '../store/auth'

const INPUT_CLASS =
  'w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 shadow-sm outline-none transition placeholder:text-stone-400 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20'
const LABEL_CLASS = 'block text-sm font-medium text-stone-700'

const DEMO_ACCOUNTS = [
  { label: 'Cliente', email: 'client@panierlocal.dz', password: 'Client123!' },
  { label: 'Producteur', email: 'producteur@panierlocal.dz', password: 'Prod123!' },
]

function safeRedirect(state) {
  const from = state?.from
  if (typeof from !== 'string' || !from.startsWith('/') || from.startsWith('//')) return null
  if (from === '/login' || from === '/register') return null
  return from
}

export default function Login() {
  const token = useAuthStore((state) => state.token)
  const user = useAuthStore((state) => state.user)
  const login = useAuthStore((state) => state.login)
  const location = useLocation()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const fromPath = safeRedirect(location.state)

  if (token && user) {
    const fallback = user.role === 'producteur' ? '/producteur' : '/'
    return <Navigate to={fromPath || fallback} replace />
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login({ email: email.trim(), password })
    } catch (err) {
      setError(err?.message || 'Connexion impossible. Vérifiez vos identifiants.')
    } finally {
      setSubmitting(false)
    }
  }

  function fillDemo(account) {
    setEmail(account.email)
    setPassword(account.password)
    setError('')
  }

  return (
    <section className="mx-auto flex max-w-6xl flex-col items-center px-4 py-10 sm:px-6 sm:py-16">
      <div className="w-full max-w-md">
        <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
            Bon retour
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-stone-900">Connexion</h1>
          <p className="mt-1 text-sm text-stone-600">Accédez à votre espace PanierLocal.</p>

          {error && (
            <Alert type="error" className="mt-5">
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className={LABEL_CLASS}>
                Adresse email
              </label>
              <input
                id="login-email"
                name="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
                placeholder="vous@exemple.dz"
                className={`${INPUT_CLASS} mt-1`}
              />
            </div>

            <div>
              <label htmlFor="login-password" className={LABEL_CLASS}>
                Mot de passe
              </label>
              <input
                id="login-password"
                name="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
                placeholder="••••••••"
                className={`${INPUT_CLASS} mt-1`}
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting && (
                <span
                  className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white"
                  aria-hidden="true"
                />
              )}
              {submitting ? 'Connexion…' : 'Se connecter'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-stone-600">
            Pas encore de compte ?{' '}
            <Link
              to="/register"
              className="font-semibold text-emerald-700 hover:text-emerald-800 hover:underline"
            >
              Créer un compte
            </Link>
          </p>
        </div>

        <div className="mt-5 rounded-2xl border border-dashed border-stone-300 bg-white/70 p-5">
          <h2 className="text-sm font-semibold text-stone-800">Comptes de démonstration</h2>
          <p className="mt-1 text-xs text-stone-500">
            Cliquez pour préremplir le formulaire (comptes créés par le script de seed).
          </p>
          <ul className="mt-3 space-y-2">
            {DEMO_ACCOUNTS.map((account) => (
              <li
                key={account.email}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-stone-50 px-3 py-2"
              >
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-stone-700">{account.label}</p>
                  <p className="truncate text-xs text-stone-500">
                    {account.email} · {account.password}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => fillDemo(account)}
                  className="rounded-md border border-stone-300 bg-white px-2.5 py-1 text-xs font-semibold text-stone-700 transition hover:bg-stone-100"
                >
                  Préremplir
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  )
}
