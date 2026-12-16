import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Alert from '../components/Alert'
import Spinner from '../components/Spinner'
import { useAuth } from '../store/auth'

export default function Register() {
  const register = useAuth((state) => state.register)
  const navigate = useNavigate()

  const [role, setRole] = useState('client')
  const [form, setForm] = useState({ full_name: '', email: '', password: '', farm_name: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value })

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      const payload = {
        email: form.email.trim(),
        password: form.password,
        full_name: form.full_name.trim(),
        role,
      }
      if (role === 'producteur') payload.farm_name = form.farm_name.trim()
      const user = await register(payload)
      navigate(user.role === 'producteur' ? '/producteur' : '/', { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-md space-y-6">
      <div className="space-y-1 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">Créer un compte</h1>
        <p className="text-sm text-slate-500">
          Choisissez votre profil pour commander ou vendre vos produits.
        </p>
      </div>

      <form
        onSubmit={submit}
        className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <Alert variant="error">{error}</Alert>

        <div className="grid grid-cols-2 gap-2">
          {[
            { value: 'client', label: '🛒 Client', hint: 'Je commande' },
            { value: 'producteur', label: '🌱 Producteur', hint: 'Je vends' },
          ].map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => setRole(option.value)}
              className={`rounded-xl border px-3 py-2.5 text-left transition-colors ${
                role === option.value
                  ? 'border-emerald-500 bg-emerald-50 text-emerald-900'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
              }`}
            >
              <span className="block text-sm font-semibold">{option.label}</span>
              <span className="block text-xs opacity-75">{option.hint}</span>
            </button>
          ))}
        </div>

        <label className="block space-y-1.5">
          <span className="text-sm font-medium text-slate-700">Nom complet</span>
          <input
            type="text"
            required
            minLength={2}
            value={form.full_name}
            onChange={update('full_name')}
            placeholder="Yacine Haddad"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </label>

        {role === 'producteur' && (
          <label className="block space-y-1.5">
            <span className="text-sm font-medium text-slate-700">Nom de l'exploitation</span>
            <input
              type="text"
              required
              value={form.farm_name}
              onChange={update('farm_name')}
              placeholder="Ferme El Baraka"
              className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
            />
          </label>
        )}

        <label className="block space-y-1.5">
          <span className="text-sm font-medium text-slate-700">Email</span>
          <input
            type="email"
            required
            autoComplete="email"
            value={form.email}
            onChange={update('email')}
            placeholder="vous@exemple.dz"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </label>

        <label className="block space-y-1.5">
          <span className="text-sm font-medium text-slate-700">Mot de passe</span>
          <input
            type="password"
            required
            minLength={8}
            maxLength={72}
            autoComplete="new-password"
            value={form.password}
            onChange={update('password')}
            placeholder="8 caractères minimum"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </label>

        <button
          type="submit"
          disabled={loading}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-emerald-700 disabled:opacity-60"
        >
          {loading && <Spinner className="h-4 w-4" />}
          Créer mon compte
        </button>

        <p className="text-center text-sm text-slate-500">
          Déjà inscrit ?{' '}
          <Link to="/login" className="font-semibold text-emerald-700 hover:underline">
            Se connecter
          </Link>
        </p>
      </form>
    </div>
  )
}
