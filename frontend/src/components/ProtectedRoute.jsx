import { Link, Navigate, useLocation } from 'react-router-dom'
import { ROLE_LABELS } from '../lib/format'
import { useAuthStore } from '../store/auth'

/**
 * Guards private pages: unauthenticated visitors are sent to /login,
 * logged-in users with the wrong role see a clear "Accès réservé" page.
 */
export default function ProtectedRoute({ allowedRoles, children }) {
  const token = useAuthStore((state) => state.token)
  const user = useAuthStore((state) => state.user)
  const location = useLocation()

  if (!token || !user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    const expected = allowedRoles.map((role) => ROLE_LABELS[role] || role).join(' ou ')
    return (
      <section className="mx-auto max-w-xl px-4 py-16 text-center">
        <p className="text-5xl" aria-hidden="true">
          🔒
        </p>
        <h1 className="mt-4 text-2xl font-bold text-stone-900">Accès réservé</h1>
        <p className="mt-2 text-stone-600">
          Cette page est réservée aux comptes de type {expected}. Vous êtes connecté(e) avec un
          compte {ROLE_LABELS[user.role] || user.role}.
        </p>
        <Link
          to="/"
          className="mt-6 inline-flex rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700"
        >
          Retour au catalogue
        </Link>
      </section>
    )
  }

  return children
}
