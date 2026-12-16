import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Alert from '../components/Alert'
import ProductCard from '../components/ProductCard'
import { apiFetch } from '../api/client'
import { useAuth } from '../store/auth'
import { useCart } from '../store/cart'

const CATEGORIES = [
  { value: '', label: 'Tous' },
  { value: 'fruits', label: '🍎 Fruits' },
  { value: 'legumes', label: '🥕 Légumes' },
  { value: 'autres', label: '🧺 Autres' },
]

function SkeletonCard() {
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
      <div className="h-32 animate-pulse bg-slate-100" />
      <div className="space-y-3 p-4">
        <div className="h-4 w-2/3 animate-pulse rounded bg-slate-100" />
        <div className="h-3 w-1/2 animate-pulse rounded bg-slate-100" />
        <div className="h-8 w-full animate-pulse rounded-xl bg-slate-100" />
      </div>
    </div>
  )
}

export default function Home() {
  const { token, user } = useAuth()
  const addItem = useCart((state) => state.addItem)
  const navigate = useNavigate()

  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionError, setActionError] = useState('')
  const [category, setCategory] = useState('')
  const [seasonOnly, setSeasonOnly] = useState(false)
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query.trim()), 300)
    return () => clearTimeout(timer)
  }, [query])

  useEffect(() => {
    const controller = new AbortController()

    const load = async () => {
      setLoading(true)
      setError('')
      const params = new URLSearchParams()
      if (category) params.set('category', category)
      if (seasonOnly) params.set('season', 'true')
      if (debouncedQuery) params.set('q', debouncedQuery)
      try {
        const data = await apiFetch(`/api/products?${params.toString()}`, {
          signal: controller.signal,
        })
        setProducts(data)
      } catch (err) {
        if (err.name !== 'AbortError') setError(err.message)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    load()
    return () => controller.abort()
  }, [category, seasonOnly, debouncedQuery, reloadKey])

  const isClient = Boolean(token && user?.role === 'client')

  const handleAdd = async (product) => {
    setActionError('')
    if (!token || !user) {
      navigate('/login')
      return false
    }
    try {
      await addItem(product.id, '1')
      return true
    } catch (err) {
      setActionError(err.message)
      return false
    }
  }

  return (
    <div className="space-y-8">
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-700 via-emerald-600 to-lime-600 px-6 py-10 text-white shadow-sm sm:px-10 sm:py-12">
        <div className="relative z-10 max-w-2xl space-y-4">
          <span className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold tracking-wide uppercase">
            Circuit court · Commande multi-producteurs
          </span>
          <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">
            Le bon produit, directement du producteur à votre panier.
          </h1>
          <p className="text-sm text-emerald-50 sm:text-base">
            Remplissez un panier unique auprès de plusieurs fermes locales. À la validation, chaque
            producteur reçoit sa propre sous-commande — et les produits frais en fin de course
            passent automatiquement à -40 %.
          </p>
          <div className="flex flex-wrap gap-2 pt-1 text-xs font-semibold">
            <span className="rounded-full bg-white/15 px-3 py-1.5">
              🌿 Badge « Produit de saison »
            </span>
            <span className="rounded-full bg-white/15 px-3 py-1.5">♻️ Remise anti-gaspi -40 %</span>
            <span className="rounded-full bg-white/15 px-3 py-1.5">
              📦 1 commande, N sous-commandes
            </span>
          </div>
        </div>
        <span
          className="pointer-events-none absolute -right-4 -bottom-8 text-[9rem] opacity-20 select-none sm:text-[12rem]"
          aria-hidden="true"
        >
          🥕
        </span>
      </section>

      <section className="space-y-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((item) => (
              <button
                key={item.value}
                type="button"
                onClick={() => setCategory(item.value)}
                className={`rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors ${
                  category === item.value
                    ? 'border-emerald-600 bg-emerald-600 text-white'
                    : 'border-slate-200 bg-white text-slate-600 hover:border-emerald-300 hover:text-emerald-800'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <label className="relative flex-1">
              <span className="sr-only">Rechercher un produit</span>
              <input
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Rechercher (tomate, fraise…)"
                className="w-full rounded-xl border border-slate-200 bg-white py-2 pr-3 pl-9 text-sm shadow-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
              />
              <span className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-slate-400">
                🔍
              </span>
            </label>
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-sm font-semibold text-emerald-800 select-none">
              <input
                type="checkbox"
                checked={seasonOnly}
                onChange={(event) => setSeasonOnly(event.target.checked)}
                className="h-4 w-4 accent-emerald-600"
              />
              De saison uniquement
            </label>
          </div>
        </div>

        <Alert variant="error">{actionError}</Alert>

        {error && (
          <Alert variant="error">
            {error}{' '}
            <button
              type="button"
              className="font-semibold underline"
              onClick={() => setReloadKey((key) => key + 1)}
            >
              Réessayer
            </button>
          </Alert>
        )}

        {loading ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, index) => (
              <SkeletonCard key={index} />
            ))}
          </div>
        ) : products.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
            <p className="text-4xl" aria-hidden="true">
              🧺
            </p>
            <h2 className="mt-3 text-lg font-bold text-slate-800">Aucun produit trouvé</h2>
            <p className="mt-1 text-sm text-slate-500">
              Essayez de modifier vos filtres ou votre recherche.
            </p>
          </div>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {products.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
                canOrder={isClient}
                isLoggedIn={Boolean(token)}
                onAdd={handleAdd}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
