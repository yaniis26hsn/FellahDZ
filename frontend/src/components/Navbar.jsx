import { Link, NavLink, useNavigate } from 'react-router-dom'
import { ROLE_LABELS } from '../lib/format'
import Icon from './Icon'
import ThemeToggle from './ThemeToggle'
import { useAuthStore } from '../store/auth'
import { useCartStore } from '../store/cart'

function navLinkClass({ isActive }) {
  return `rounded-lg px-2 py-2 text-sm font-medium sm:px-3 transition ${
    isActive
      ? 'bg-emerald-50 text-emerald-800'
      : 'text-stone-600 hover:bg-stone-100 hover:text-stone-900'
  }`
}

export default function Navbar() {
  const token = useAuthStore((state) => state.token)
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)
  const navigate = useNavigate()
  const cartCount = useCartStore((state) => state.items.length)
  const isAuthenticated = Boolean(token && user)

  function handleLogout() {
    logout()
    navigate('/')
  }

  return (
    <header className="sticky top-0 z-20 border-b border-stone-200 bg-white/90 backdrop-blur">
      <nav
        className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-6"
        aria-label="Navigation principale"
      >
        <Link
          to="/"
          className="flex items-center gap-2 text-lg font-bold tracking-tight text-emerald-800"
        >
          <span
            aria-hidden="true"
            className="grid h-8 w-8 place-items-center rounded-full bg-emerald-600 text-base text-white shadow-sm"
          >
            <Icon name="panier" className="h-5 w-5" />
          </span>
          PanierLocal
        </Link>

        <div className="flex w-full flex-wrap items-center gap-0.5 sm:w-auto sm:flex-1 sm:justify-end sm:gap-2">
          <NavLink to="/" end className={navLinkClass}>
            Catalogue
          </NavLink>

          <NavLink to="/saisons" className={navLinkClass}>
            Saisons
          </NavLink>
          <ThemeToggle />
          {user?.role !== 'producteur' && (
            <NavLink to="/panier" className={navLinkClass}>
              Panier
              {cartCount > 0 && (
                <span className="ml-1.5 rounded-full bg-emerald-600 px-1.5 py-0.5 text-xs text-white">
                  {cartCount}
                </span>
              )}
            </NavLink>
          )}

          {isAuthenticated && (
            <NavLink to="/commandes" className={navLinkClass}>
              Commandes
            </NavLink>
          )}

          {isAuthenticated && user.role === 'producteur' && (
            <NavLink to="/producteur" className={navLinkClass}>
              Espace producteur
            </NavLink>
          )}

          {isAuthenticated ? (
            <>
              <span className="hidden items-center gap-2 rounded-full bg-stone-100 px-3 py-1.5 text-xs font-medium text-stone-700 sm:inline-flex">
                <span className="max-w-40 truncate">
                  {user.role === 'producteur' && user.farm_name ? user.farm_name : user.full_name}
                </span>
                <span className="rounded-full bg-white px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-emerald-700">
                  {ROLE_LABELS[user.role] || user.role}
                </span>
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-lg px-2 py-2 text-sm font-medium sm:px-3 text-stone-600 transition hover:bg-stone-100 hover:text-stone-900"
              >
                Déconnexion
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className={navLinkClass}>
                Connexion
              </NavLink>
              <Link
                to="/register"
                className="rounded-lg bg-emerald-600 px-3.5 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700"
              >
                Créer un compte
              </Link>
            </>
          )}
        </div>
      </nav>
    </header>
  )
}
