import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../store/auth'
import { useCart } from '../store/cart'

function navClass({ isActive }) {
  return `rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
    isActive
      ? 'bg-emerald-100 text-emerald-900'
      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
  }`
}

export default function Navbar() {
  const { token, user, logout } = useAuth()
  const cart = useCart((state) => state.cart)
  const clearLocal = useCart((state) => state.clearLocal)
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    clearLocal()
    navigate('/')
  }

  const itemCount = cart?.item_count ?? 0

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
        <Link to="/" className="flex items-center gap-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-600 text-lg text-white shadow-sm">
            🧺
          </span>
          <span className="leading-tight">
            <span className="block text-lg font-extrabold tracking-tight text-slate-900">
              PanierLocal
            </span>
            <span className="block text-[11px] font-medium tracking-wide text-emerald-700 uppercase">
              Circuit court · DZ
            </span>
          </span>
        </Link>

        <nav className="order-3 flex w-full items-center gap-1 overflow-x-auto sm:order-2 sm:ml-4 sm:w-auto">
          <NavLink to="/" end className={navClass}>
            Accueil
          </NavLink>
          {user?.role === 'client' && (
            <>
              <NavLink to="/panier" className={navClass}>
                Panier
                {itemCount > 0 && (
                  <span className="ml-1.5 inline-flex min-w-5 items-center justify-center rounded-full bg-emerald-600 px-1.5 py-0.5 text-[11px] font-bold text-white">
                    {itemCount}
                  </span>
                )}
              </NavLink>
              <NavLink to="/commandes" className={navClass}>
                Mes commandes
              </NavLink>
            </>
          )}
          {user?.role === 'producteur' && (
            <NavLink to="/producteur" className={navClass}>
              Tableau de bord
            </NavLink>
          )}
        </nav>

        <div className="order-2 ml-auto flex items-center gap-2 sm:order-3">
          {token && user ? (
            <>
              <div className="hidden text-right sm:block">
                <p className="text-sm font-semibold text-slate-800">{user.full_name}</p>
                <p className="text-xs text-slate-500">
                  {user.role === 'producteur' ? user.farm_name || 'Producteur' : 'Client'}
                </p>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 transition-colors hover:border-slate-300 hover:bg-slate-50 hover:text-slate-900"
              >
                Déconnexion
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              >
                Connexion
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-emerald-600 px-3.5 py-1.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-emerald-700"
              >
                Créer un compte
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  )
}
