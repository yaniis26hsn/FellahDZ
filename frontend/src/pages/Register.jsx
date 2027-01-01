import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import Alert from '../components/Alert'
import { useAuthStore } from '../store/auth'

const INPUT_CLASS =
  'w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 shadow-sm outline-none transition placeholder:text-stone-400 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20'
const LABEL_CLASS = 'block text-sm font-medium text-stone-700'

const ROLE_OPTIONS = [
  { value: 'client', title: 'Client', description: 'Je commande auprès des producteurs.' },
  { value: 'producteur', title: 'Producteur', description: 'Je vends mes produits.' },
]

export default function Register() {
  const token = useAuthStore((state) => state.token)
  const user = useAuthStore((state) => state.user)
  const register = useAuthStore((state) => state.register)
  const location = useLocation()

  const [role, setRole] = useState(location.state?.role === 'producteur' ? 'producteur' : 'client')
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    farm_name: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (token && user) {
    return <Navigate to={user.role === 'producteur' ? '/producteur' : '/'} replace />
  }

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    if (role === 'producteur' && !form.farm_name.trim()) {
      setError("Le nom de l'exploitation est obligatoire pour un compte producteur.")
      return
    }
    setSubmitting(true)
    try {
      await register({
        email: form.email.trim(),
        password: form.password,
        full_name: form.full_name.trim(),
        role,
        farm_name: role === 'producteur' ? form.farm_name.trim() : null,
      })
    } catch (err) {
      setError(err?.message || 'Impossible de créer le compte.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="mx-auto flex max-w-6xl flex-col items-center px-4 py-10 sm:px-6 sm:py-16">
      <div className="w-full max-w-lg">
        <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
            Bienvenue
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-stone-900">Créer un compte</h1>
          <p className="mt-1 text-sm text-stone-600">Rejoignez PanierLocal en quelques secondes.</p>

          {error && (
            <Alert type="error" className="mt-5">
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <fieldset>
              <legend className={LABEL_CLASS}>Je crée un compte</legend>
              <div className="mt-2 grid grid-cols-2 gap-3">
                {ROLE_OPTIONS.map((option) => (
                  <label
                    key={option.value}
                    className={`cursor-pointer rounded-xl border p-3 transition ${
                      role === option.value
                        ? 'border-emerald-600 bg-emerald-50 ring-1 ring-emerald-600'
                        : 'border-stone-200 bg-white hover:border-stone-300'
                    }`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value={option.value}
                      checked={role === option.value}
                      onChange={() => setRole(option.value)}
                      className="sr-only"
                    />
                    <span className="block text-sm font-semibold text-stone-900">
                      {option.title}
                    </span>
                    <span className="mt-0.5 block text-xs text-stone-600">
                      {option.description}
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>

            <div>
              <label htmlFor="register-fullname" className={LABEL_CLASS}>
                Nom complet
              </label>
              <input
                id="register-fullname"
                name="full_name"
                type="text"
                autoComplete="name"
                value={form.full_name}
                onChange={handleChange}
                required
                minLength={2}
                maxLength={120}
                placeholder="Ex. Amina Benali"
                className={`${INPUT_CLASS} mt-1`}
              />
            </div>

            <div>
              <label htmlFor="register-email" className={LABEL_CLASS}>
                Adresse email
              </label>
              <input
                id="register-email"
                name="email"
                type="email"
                autoComplete="email"
                value={form.email}
                onChange={handleChange}
                required
                placeholder="vous@exemple.dz"
                className={`${INPUT_CLASS} mt-1`}
              />
            </div>

            <div>
              <label htmlFor="register-password" className={LABEL_CLASS}>
                Mot de passe
              </label>
              <input
                id="register-password"
                name="password"
                type="password"
                autoComplete="new-password"
                value={form.password}
                onChange={handleChange}
                required
                minLength={8}
                maxLength={72}
                placeholder="8 caractères minimum"
                className={`${INPUT_CLASS} mt-1`}
              />
              <p className="mt-1 text-xs text-stone-500">
                8 caractères minimum. Utilisez un mot de passe unique.
              </p>
            </div>

            {role === 'producteur' && (
              <div>
                <label htmlFor="register-farm" className={LABEL_CLASS}>
                  Nom de l&apos;exploitation
                </label>
                <input
                  id="register-farm"
                  name="farm_name"
                  type="text"
                  autoComplete="organization"
                  value={form.farm_name}
                  onChange={handleChange}
                  required
                  maxLength={160}
                  placeholder="Ex. Ferme El Baraka"
                  className={`${INPUT_CLASS} mt-1`}
                />
                <p className="mt-1 text-xs text-stone-500">
                  Ce nom sera affiché à côté de vos produits dans le catalogue.
                </p>
              </div>
            )}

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
              {submitting ? 'Création du compte…' : 'Créer mon compte'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-stone-600">
            Déjà inscrit ?{' '}
            <Link
              to="/login"
              className="font-semibold text-emerald-700 hover:text-emerald-800 hover:underline"
            >
              Se connecter
            </Link>
          </p>
        </div>
      </div>
    </section>
  )
}
