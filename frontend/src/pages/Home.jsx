import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import AddToCartButton from '../components/AddToCartButton'
import Icon from '../components/Icon'
import Alert from '../components/Alert'
import ProductCard from '../components/ProductCard'
import { apiFetch } from '../api/client'
import { CATEGORY_OPTIONS } from '../lib/format'
import { useAuthStore } from '../store/auth'

const PAGE_SIZE = 24

const INPUT_CLASS =
  'w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 shadow-sm outline-none transition placeholder:text-stone-400 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20'

const HERO_POINTS = [
  {
    icon: 'legumes',
    title: 'Des producteurs locaux',
    description: 'Des fermes et exploitations de proximité, réunies au même endroit.',
  },
  {
    icon: 'prix',
    title: 'Le prix du producteur',
    description: 'Chaque produit est affiché au prix fixé par celui qui le cultive.',
  },
  {
    icon: 'panier',
    title: 'Un panier, plusieurs fermes',
    description: 'Composez un seul panier et laissez-le se répartir par producteur.',
  },
]

function buildQuery(filters, offset) {
  const params = new URLSearchParams()
  if (filters.q.trim()) params.set('q', filters.q.trim())
  if (filters.category) params.set('category', filters.category)
  params.set('limit', String(PAGE_SIZE))
  params.set('offset', String(offset))
  return params.toString()
}

export default function Home() {
  const token = useAuthStore((state) => state.token)
  const user = useAuthStore((state) => state.user)

  const [searchInput, setSearchInput] = useState('')
  const [category, setCategory] = useState('')
  const [appliedQuery, setAppliedQuery] = useState('')
  const [products, setProducts] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [loadingMore, setLoadingMore] = useState(false)
  const [moreError, setMoreError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function loadCatalog() {
      setLoading(true)
      setError('')
      setMoreError('')
      try {
        const query = buildQuery({ q: appliedQuery, category }, 0)
        const data = await apiFetch(`/api/products?${query}`, {
          token: null,
          signal: controller.signal,
        })
        setProducts(data.items)
        setTotal(data.total)
      } catch (err) {
        if (err?.name === 'AbortError') return
        setError(err?.message || 'Impossible de charger le catalogue.')
        setProducts([])
        setTotal(0)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    loadCatalog()
    return () => controller.abort()
  }, [appliedQuery, category, reloadKey])

  async function handleLoadMore() {
    setLoadingMore(true)
    setMoreError('')
    try {
      const query = buildQuery({ q: appliedQuery, category }, products.length)
      const data = await apiFetch(`/api/products?${query}`, { token: null })
      setProducts((current) => {
        const known = new Set(current.map((item) => item.id))
        return [...current, ...data.items.filter((item) => !known.has(item.id))]
      })
      setTotal(data.total)
    } catch (err) {
      setMoreError(err?.message || 'Impossible de charger la suite du catalogue.')
    } finally {
      setLoadingMore(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    setAppliedQuery(searchInput)
  }

  function handleReset() {
    setSearchInput('')
    setAppliedQuery('')
    setCategory('')
  }

  const hasFilters = Boolean(appliedQuery.trim() || category)
  const isProducer = Boolean(token && user?.role === 'producteur')

  return (
    <>
      <section className="border-b border-stone-200 hero">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-8 sm:px-6 sm:py-10 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full bg-white/80 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-emerald-700 ring-1 ring-emerald-200">
              <span aria-hidden="true">🌱</span> Circuit court · Producteurs algériens
            </p>
            <h1 className="mt-4 max-w-2xl text-3xl font-extrabold tracking-tight text-stone-900 sm:text-4xl lg:text-5xl">
              Le bon produit, <span className="text-emerald-700">directement du producteur</span>.
            </h1>
            <p className="mt-4 max-w-xl text-base leading-relaxed text-stone-600 sm:text-lg">
              PanierLocal rapproche les petits producteurs algériens des consommateurs : découvrez
              les produits de la ferme, comparez les prix et achetez en circuit court.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              {isProducer ? (
                <Link
                  to="/producteur"
                  className="rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700"
                >
                  Gérer mes produits
                </Link>
              ) : (
                <Link
                  to="/register"
                  state={{ role: 'producteur' }}
                  className="rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700"
                >
                  Devenir producteur
                </Link>
              )}
              <a
                href="#catalogue"
                className="rounded-lg border border-stone-300 bg-white px-4 py-2.5 text-sm font-semibold text-stone-700 transition hover:bg-stone-50"
              >
                Parcourir le catalogue
              </a>
            </div>
          </div>

          <ul className="space-y-3 rounded-2xl border border-white/70 bg-white/75 p-5 shadow-sm backdrop-blur">
            {HERO_POINTS.map((point) => (
              <li key={point.title} className="flex gap-3">
                <span
                  className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-emerald-100 text-lg"
                  aria-hidden="true"
                >
                  <Icon name={point.icon} />
                </span>
                <div>
                  <p className="text-sm font-semibold text-stone-900">{point.title}</p>
                  <p className="text-sm text-stone-600">{point.description}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section id="catalogue" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-10 sm:px-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
              Catalogue
            </p>
            <h2 className="mt-1 text-2xl font-bold tracking-tight text-stone-900">
              Les produits des producteurs
            </h2>
          </div>
          <p className="text-sm text-stone-600" aria-live="polite">
            {loading ? 'Chargement…' : `${total} produit${total > 1 ? 's' : ''}`}
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          role="search"
          className="mt-5 grid gap-3 rounded-2xl border border-stone-200 bg-white p-4 shadow-sm sm:grid-cols-[minmax(0,1fr)_auto_auto_auto] sm:items-end"
        >
          <div>
            <label
              htmlFor="catalog-search"
              className="block text-xs font-semibold uppercase tracking-wide text-stone-500"
            >
              Recherche
            </label>
            <input
              id="catalog-search"
              type="search"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Nom ou description (ex. tomates)"
              maxLength={120}
              className={`${INPUT_CLASS} mt-1`}
            />
          </div>

          <div>
            <label
              htmlFor="catalog-category"
              className="block text-xs font-semibold uppercase tracking-wide text-stone-500"
            >
              Catégorie
            </label>
            <select
              id="catalog-category"
              value={category}
              onChange={(event) => setCategory(event.target.value)}
              className={`${INPUT_CLASS} mt-1 sm:w-44`}
            >
              <option value="">Toutes</option>
              {CATEGORY_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700"
          >
            Rechercher
          </button>

          {hasFilters && (
            <button
              type="button"
              onClick={handleReset}
              className="rounded-lg border border-stone-300 bg-white px-4 py-2 text-sm font-semibold text-stone-700 transition hover:bg-stone-50"
            >
              Réinitialiser
            </button>
          )}
        </form>

        <div className="mt-7">
          {loading ? (
            <div role="status" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <span className="sr-only">Chargement du catalogue…</span>
              {[1, 2, 3].map((n) => (
                <div key={n} className="h-72 animate-pulse rounded-2xl bg-stone-200" />
              ))}
            </div>
          ) : error ? (
            <Alert type="error" title="Impossible de charger le catalogue">
              <p>{error}</p>
              <button
                type="button"
                onClick={() => setReloadKey((key) => key + 1)}
                className="mt-2 rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-50"
              >
                Réessayer
              </button>
            </Alert>
          ) : products.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-stone-300 bg-white px-6 py-14 text-center">
              <p className="text-4xl" aria-hidden="true">
                🧺
              </p>
              <h3 className="mt-3 text-lg font-semibold text-stone-900">
                {hasFilters
                  ? 'Aucun produit ne correspond à votre recherche'
                  : 'Aucun produit pour le moment'}
              </h3>
              <p className="mx-auto mt-1 max-w-md text-sm text-stone-600">
                {hasFilters
                  ? 'Essayez un autre mot-clé ou une autre catégorie.'
                  : "Les producteurs n'ont pas encore publié de produits. Revenez bientôt !"}
              </p>
              {hasFilters && (
                <button
                  type="button"
                  onClick={handleReset}
                  className="mt-5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700"
                >
                  Réinitialiser les filtres
                </button>
              )}
            </div>
          ) : (
            <>
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {products.map((product) => (
                  <div key={product.id} className="flex flex-col gap-2">
                    <ProductCard product={product} />
                    {product.is_seasonal && (
                      <span className="text-xs font-semibold text-emerald-700">
                        🌿 Produit de saison
                      </span>
                    )}
                    <AddToCartButton product={product} />
                  </div>
                ))}
              </div>

              {moreError && (
                <Alert type="error" className="mt-6">
                  {moreError}
                </Alert>
              )}

              {products.length < total && (
                <div className="mt-8 flex flex-col items-center gap-2">
                  <button
                    type="button"
                    onClick={handleLoadMore}
                    disabled={loadingMore}
                    className="rounded-lg border border-emerald-600 bg-white px-4 py-2 text-sm font-semibold text-emerald-700 transition hover:bg-emerald-50 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {loadingMore ? 'Chargement…' : 'Afficher plus de produits'}
                  </button>
                  <p className="text-xs text-stone-500">
                    {products.length} sur {total} produit{total > 1 ? 's' : ''} affiché
                    {products.length > 1 ? 's' : ''}
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      </section>
    </>
  )
}
