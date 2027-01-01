import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Alert from '../components/Alert'
import ProductForm from '../components/ProductForm'
import Spinner from '../components/Spinner'
import { apiFetch } from '../api/client'
import { CATEGORY_LABELS, formatDate, formatQuantity, formatUnitPrice } from '../lib/format'
import { useAuthStore } from '../store/auth'

const EMPTY_FORM = {
  name: '',
  description: '',
  category: 'legumes',
  unit_type: 'poids',
  price_per_unit: '',
  stock: '',
  is_fresh: true,
  harvest_date: '',
  waste_threshold: '0',
}

// The API stores naive UTC; the datetime-local input works in local time.
function toLocalInput(value) {
  if (!value) return ''
  const date = new Date(`${value.slice(0, 19)}Z`)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}

function productToForm(product) {
  return {
    name: product.name,
    description: product.description || '',
    category: product.category,
    unit_type: product.unit_type,
    price_per_unit: product.price_per_unit,
    stock: product.stock,
    is_fresh: Boolean(product.is_fresh),
    harvest_date: toLocalInput(product.harvest_date),
    waste_threshold: product.waste_threshold ?? '0',
  }
}

function toHarvestIso(value) {
  return value ? new Date(value).toISOString() : null
}

function buildPayload(form) {
  return {
    name: form.name.trim(),
    description: form.description.trim() || null,
    category: form.category,
    unit_type: form.unit_type,
    price_per_unit: String(form.price_per_unit).trim(),
    stock: String(form.stock).trim(),
    is_fresh: form.is_fresh,
    harvest_date: form.is_fresh ? toHarvestIso(form.harvest_date) : null,
    waste_threshold: String(form.waste_threshold).trim() || '0',
  }
}

export default function ProducerDashboard() {
  const token = useAuthStore((state) => state.token)
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)
  const navigate = useNavigate()

  const formSectionRef = useRef(null)
  const nameInputRef = useRef(null)

  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  const [form, setForm] = useState(EMPTY_FORM)
  const [editingId, setEditingId] = useState(null)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [formSuccess, setFormSuccess] = useState('')

  const [rowError, setRowError] = useState('')
  const [rowSuccess, setRowSuccess] = useState('')
  const [busyId, setBusyId] = useState(null)

  useEffect(() => {
    const controller = new AbortController()

    async function loadProducts() {
      setLoading(true)
      setLoadError('')
      try {
        const data = await apiFetch('/api/products/mine?limit=100', {
          token,
          signal: controller.signal,
        })
        setProducts(data.items)
      } catch (error) {
        if (error?.name === 'AbortError') return
        if (error?.status === 401) {
          logout()
          navigate('/login', { replace: true })
          return
        }
        setLoadError(error?.message || 'Impossible de charger vos produits.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    loadProducts()
    return () => controller.abort()
  }, [token, reloadKey, logout, navigate])

  function handleAuthFailure(error) {
    if (error?.status === 401) {
      logout()
      navigate('/login', { replace: true })
      return true
    }
    return false
  }

  function handleFormChange(event) {
    const { name, value, type, checked } = event.target
    setForm((current) => {
      const next = { ...current, [name]: type === 'checkbox' ? checked : value }
      if (name === 'is_fresh' && !checked) next.harvest_date = ''
      return next
    })
  }

  function resetForm() {
    setForm(EMPTY_FORM)
    setEditingId(null)
    setFormError('')
  }

  function scrollToForm() {
    formSectionRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    window.setTimeout(() => nameInputRef.current?.focus(), 250)
  }

  function handleStartCreate() {
    resetForm()
    setFormSuccess('')
    scrollToForm()
  }

  function handleStartEdit(product) {
    setForm(productToForm(product))
    setEditingId(product.id)
    setFormError('')
    setFormSuccess('')
    setRowError('')
    setRowSuccess('')
    scrollToForm()
  }

  function handleCancelEdit() {
    resetForm()
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')
    setFormSuccess('')
    setSaving(true)
    const isEditing = editingId !== null
    try {
      const saved = await apiFetch(isEditing ? `/api/products/${editingId}` : '/api/products', {
        method: isEditing ? 'PATCH' : 'POST',
        token,
        body: buildPayload(form),
      })
      setProducts((current) =>
        isEditing
          ? current.map((item) => (item.id === saved.id ? saved : item))
          : [saved, ...current],
      )
      setFormSuccess(
        isEditing
          ? 'Les modifications ont été enregistrées.'
          : `« ${saved.name} » a été ajouté à votre catalogue.`,
      )
      setForm(EMPTY_FORM)
      setEditingId(null)
    } catch (error) {
      if (!handleAuthFailure(error)) {
        setFormError(error?.message || "Impossible d'enregistrer le produit.")
      }
    } finally {
      setSaving(false)
    }
  }

  async function handleToggleActive(product) {
    setRowError('')
    setRowSuccess('')
    if (
      product.is_active &&
      !window.confirm(
        `Désactiver « ${product.name} » ? Il ne sera plus visible dans le catalogue public.`,
      )
    ) {
      return
    }

    setBusyId(product.id)
    try {
      let updated
      if (product.is_active) {
        await apiFetch(`/api/products/${product.id}`, { method: 'DELETE', token })
        updated = { ...product, is_active: false }
        setRowSuccess(`« ${product.name} » a été désactivé.`)
      } else {
        updated = await apiFetch(`/api/products/${product.id}`, {
          method: 'PATCH',
          token,
          body: { is_active: true },
        })
        setRowSuccess(`« ${product.name} » est de nouveau visible dans le catalogue.`)
      }
      setProducts((current) => current.map((item) => (item.id === product.id ? updated : item)))
      if (editingId === product.id) {
        setForm(productToForm(updated))
      }
    } catch (error) {
      if (!handleAuthFailure(error)) {
        setRowError(error?.message || "L'action n'a pas pu être effectuée.")
      }
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
            Espace producteur
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-stone-900 sm:text-3xl">
            Mon catalogue
          </h1>
          <p className="mt-1 text-sm text-stone-600">
            {user?.farm_name ? `${user.farm_name} · ` : ''}Gérez vos produits et leur visibilité.
          </p>
          <p className="mt-2 flex flex-wrap gap-2 text-sm font-medium">
            <span className="rounded-full bg-emerald-50 px-3 py-1 text-emerald-800">
              {products.filter((product) => product.is_active).length} en vente
            </span>
            <span className="rounded-full bg-red-50 px-3 py-1 text-red-800">
              {products.filter((product) => Number(product.stock) <= 0).length} en rupture
            </span>
          </p>
        </div>
        <button
          type="button"
          onClick={handleStartCreate}
          className="self-start rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 sm:self-auto"
        >
          + Nouveau produit
        </button>
      </header>

      <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,420px)_minmax(0,1fr)] lg:items-start">
        <div
          ref={formSectionRef}
          className="scroll-mt-24 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:p-6 lg:sticky lg:top-24"
        >
          <ProductForm
            form={form}
            editing={editingId !== null}
            saving={saving}
            error={formError}
            success={formSuccess}
            onChange={handleFormChange}
            onSubmit={handleSubmit}
            onCancel={handleCancelEdit}
            nameInputRef={nameInputRef}
          />
        </div>

        <section aria-labelledby="my-products-title" className="min-w-0">
          <div className="flex items-center justify-between gap-3">
            <h2 id="my-products-title" className="text-lg font-bold text-stone-900">
              Mes produits
            </h2>
            {!loading && !loadError && (
              <span className="rounded-full bg-stone-100 px-2.5 py-1 text-xs font-medium text-stone-600">
                {products.length} produit{products.length > 1 ? 's' : ''}
              </span>
            )}
          </div>

          {rowError && (
            <Alert type="error" className="mt-4">
              {rowError}
            </Alert>
          )}
          {rowSuccess && (
            <Alert type="success" className="mt-4">
              {rowSuccess}
            </Alert>
          )}

          <div className="mt-4">
            {loading ? (
              <div className="grid min-h-48 place-items-center rounded-2xl border border-dashed border-stone-300 bg-white/60">
                <Spinner label="Chargement de vos produits…" />
              </div>
            ) : loadError ? (
              <Alert type="error" title="Impossible de charger vos produits">
                <p>{loadError}</p>
                <button
                  type="button"
                  onClick={() => setReloadKey((key) => key + 1)}
                  className="mt-2 rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-50"
                >
                  Réessayer
                </button>
              </Alert>
            ) : products.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-stone-300 bg-white px-6 py-12 text-center">
                <p className="text-4xl" aria-hidden="true">
                  🌱
                </p>
                <h3 className="mt-3 text-base font-semibold text-stone-900">
                  Votre catalogue est vide
                </h3>
                <p className="mx-auto mt-1 max-w-sm text-sm text-stone-600">
                  Ajoutez votre premier produit avec le formulaire pour qu&apos;il apparaisse dans
                  le catalogue public.
                </p>
                <button
                  type="button"
                  onClick={handleStartCreate}
                  className="mt-5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700"
                >
                  Ajouter un produit
                </button>
              </div>
            ) : (
              <ul className="space-y-4">
                {products.map((product) => (
                  <li
                    key={product.id}
                    className={`rounded-2xl border border-stone-200 p-4 shadow-sm sm:p-5 ${
                      product.is_active ? 'bg-white' : 'bg-stone-50'
                    }`}
                  >
                    <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3
                            className={`text-base font-semibold ${
                              product.is_active ? 'text-stone-900' : 'text-stone-500 line-through'
                            }`}
                          >
                            {product.name}
                          </h3>
                          <span
                            className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                              product.is_active
                                ? 'bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200'
                                : 'bg-stone-200 text-stone-600'
                            }`}
                          >
                            {product.is_active ? 'Actif' : 'Désactivé'}
                          </span>
                          <span className="rounded-full bg-stone-100 px-2 py-0.5 text-xs font-medium text-stone-600">
                            {CATEGORY_LABELS[product.category] || product.category}
                          </span>
                          {product.is_fresh && (
                            <span className="rounded-full bg-white px-2 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-inset ring-emerald-200">
                              Frais
                            </span>
                          )}
                        </div>

                        {product.description && (
                          <p className="mt-1 line-clamp-2 text-sm text-stone-600">
                            {product.description}
                          </p>
                        )}

                        <dl className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm">
                          <div className="flex gap-1">
                            <dt className="text-stone-500">Prix :</dt>
                            <dd className="font-semibold text-emerald-800">
                              {formatUnitPrice(product.price_per_unit, product.unit_type)}
                            </dd>
                          </div>
                          <div className="flex gap-1">
                            <dt className="text-stone-500">Stock :</dt>
                            <dd className="font-medium text-stone-800">
                              {formatQuantity(product.stock, product.unit_type)}
                            </dd>
                          </div>
                          <div className="flex gap-1">
                            <dt className="text-stone-500">Seuil :</dt>
                            <dd className="font-medium text-stone-800">
                              {formatQuantity(product.waste_threshold, product.unit_type)}
                            </dd>
                          </div>
                          {product.harvest_date && (
                            <div className="flex gap-1">
                              <dt className="text-stone-500">Récolte :</dt>
                              <dd className="font-medium text-stone-800">
                                {formatDate(product.harvest_date)}
                              </dd>
                            </div>
                          )}
                        </dl>
                      </div>

                      <div className="flex shrink-0 flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => handleStartEdit(product)}
                          disabled={busyId === product.id}
                          className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs font-semibold text-stone-700 transition hover:bg-stone-50 disabled:cursor-not-allowed disabled:opacity-60"
                        >
                          Modifier
                        </button>
                        <button
                          type="button"
                          onClick={() => handleToggleActive(product)}
                          disabled={busyId === product.id}
                          className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-60 ${
                            product.is_active
                              ? 'border border-red-200 bg-white text-red-700 hover:bg-red-50'
                              : 'bg-emerald-600 text-white hover:bg-emerald-700'
                          }`}
                        >
                          {busyId === product.id
                            ? 'Patientez…'
                            : product.is_active
                              ? 'Désactiver'
                              : 'Réactiver'}
                        </button>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}
