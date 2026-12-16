import { useCallback, useEffect, useState } from 'react'
import Alert from '../components/Alert'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'
import StatusBadge from '../components/StatusBadge'
import { apiFetch } from '../api/client'
import { useAuth } from '../store/auth'
import {
  formatDA,
  formatDate,
  formatQty,
  fromLocalInput,
  nowLocalInput,
  toLocalInput,
  unitLabel,
} from '../lib/format'
import { CATEGORY_LABELS, productEmoji } from '../lib/products'

const ACTION_LABELS = {
  acceptee: 'Accepter',
  refusee: 'Refuser',
  en_preparation: 'En préparation',
  prete: 'Marquer prête',
  livree: 'Marquer livrée',
}

function ProductForm({ product, token, onSaved, onCancel }) {
  const [form, setForm] = useState(() => ({
    name: product?.name || '',
    description: product?.description || '',
    category: product?.category || 'legumes',
    unit_type: product?.unit_type || 'poids',
    price_per_unit: product ? String(Number(product.price_per_unit)) : '',
    stock: product ? String(Number(product.stock)) : '',
    is_fresh: product ? product.is_fresh : true,
    harvest_date: product?.harvest_date ? toLocalInput(product.harvest_date) : nowLocalInput(),
    waste_threshold: product ? String(Number(product.waste_threshold)) : '5',
  }))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const update = (field) => (event) => {
    const value = event.target.type === 'checkbox' ? event.target.checked : event.target.value
    setForm((previous) => ({ ...previous, [field]: value }))
  }

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    const payload = {
      name: form.name.trim(),
      description: form.description.trim() || null,
      category: form.category,
      unit_type: form.unit_type,
      price_per_unit: form.price_per_unit,
      stock: form.stock,
      is_fresh: form.is_fresh,
      harvest_date: form.is_fresh ? fromLocalInput(form.harvest_date) : null,
      waste_threshold: form.waste_threshold || '0',
    }
    if (form.is_fresh && !payload.harvest_date) {
      setError('La date de récolte est obligatoire pour un produit frais.')
      return
    }
    setSaving(true)
    try {
      const saved = await apiFetch(product ? `/api/products/${product.id}` : '/api/products', {
        method: product ? 'PUT' : 'POST',
        token,
        body: payload,
      })
      onSaved(saved)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const inputClass =
    'w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100'

  return (
    <form
      onSubmit={submit}
      className="space-y-4 rounded-2xl border border-emerald-200 bg-white p-5 shadow-sm"
    >
      <div className="flex items-center justify-between">
        <h3 className="text-base font-bold text-slate-900">
          {product ? `Modifier « ${product.name} »` : 'Nouveau produit'}
        </h3>
        <button
          type="button"
          onClick={onCancel}
          className="text-sm font-medium text-slate-500 hover:text-slate-800"
        >
          ✕ Fermer
        </button>
      </div>

      <Alert variant="error">{error}</Alert>

      <div className="grid gap-4 sm:grid-cols-2">
        <label className="space-y-1.5 sm:col-span-2">
          <span className="text-sm font-medium text-slate-700">Nom du produit</span>
          <input
            type="text"
            required
            minLength={2}
            maxLength={120}
            value={form.name}
            onChange={update('name')}
            placeholder="Tomate, Miel de montagne…"
            className={inputClass}
          />
        </label>

        <label className="space-y-1.5">
          <span className="text-sm font-medium text-slate-700">Catégorie</span>
          <select value={form.category} onChange={update('category')} className={inputClass}>
            {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1.5">
          <span className="text-sm font-medium text-slate-700">Typologie de vente</span>
          <select value={form.unit_type} onChange={update('unit_type')} className={inputClass}>
            <option value="poids">Au poids (kg, décimal)</option>
            <option value="unite">À l'unité (entier)</option>
          </select>
        </label>

        <label className="space-y-1.5">
          <span className="text-sm font-medium text-slate-700">
            Prix ({form.unit_type === 'poids' ? 'DA / kg' : 'DA / unité'})
          </span>
          <input
            type="number"
            required
            min="0.01"
            step="0.01"
            value={form.price_per_unit}
            onChange={update('price_per_unit')}
            placeholder="150.00"
            className={inputClass}
          />
        </label>

        <label className="space-y-1.5">
          <span className="text-sm font-medium text-slate-700">
            Stock ({form.unit_type === 'poids' ? 'kg' : 'unités'})
          </span>
          <input
            type="number"
            required
            min="0"
            step={form.unit_type === 'poids' ? '0.001' : '1'}
            value={form.stock}
            onChange={update('stock')}
            placeholder="40"
            className={inputClass}
          />
        </label>

        <label className="space-y-1.5 sm:col-span-2">
          <span className="text-sm font-medium text-slate-700">Description (optionnel)</span>
          <textarea
            rows={2}
            maxLength={1000}
            value={form.description}
            onChange={update('description')}
            placeholder="Quelques mots sur votre produit…"
            className={inputClass}
          />
        </label>

        <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:col-span-2">
          <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-slate-700">
            <input
              type="checkbox"
              checked={form.is_fresh}
              onChange={update('is_fresh')}
              className="h-4 w-4 accent-emerald-600"
            />
            Produit frais (éligible à la remise anti-gaspi)
          </label>

          {form.is_fresh && (
            <>
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="space-y-1.5">
                  <span className="text-sm font-medium text-slate-700">Date de récolte</span>
                  <input
                    type="datetime-local"
                    required
                    value={form.harvest_date}
                    onChange={update('harvest_date')}
                    className={inputClass}
                  />
                </label>
                <label className="space-y-1.5">
                  <span className="text-sm font-medium text-slate-700">Seuil anti-gaspi</span>
                  <input
                    type="number"
                    min="0"
                    step={form.unit_type === 'poids' ? '0.001' : '1'}
                    value={form.waste_threshold}
                    onChange={update('waste_threshold')}
                    className={inputClass}
                  />
                </label>
              </div>
              <p className="text-xs leading-relaxed text-slate-500">
                Règle automatique : si la récolte date de plus de 48 h et que le stock dépasse ce
                seuil, la remise de -40 % s'applique dynamiquement à l'affichage.
              </p>
            </>
          )}
        </div>
      </div>

      <div className="flex justify-end gap-2">
        <button
          type="button"
          onClick={onCancel}
          className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
        >
          Annuler
        </button>
        <button
          type="submit"
          disabled={saving}
          className="flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
        >
          {saving && <Spinner className="h-4 w-4" />}
          {product ? 'Enregistrer les modifications' : 'Publier le produit'}
        </button>
      </div>
    </form>
  )
}

export default function ProducerDashboard() {
  const token = useAuth((state) => state.token)

  const [tab, setTab] = useState('products')
  const [products, setProducts] = useState([])
  const [suborders, setSuborders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionError, setActionError] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [updatingId, setUpdatingId] = useState(null)
  const [deactivatingId, setDeactivatingId] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [myProducts, mySuborders] = await Promise.all([
        apiFetch('/api/products/mine', { token }),
        apiFetch('/api/suborders', { token }),
      ])
      setProducts(myProducts)
      setSuborders(mySuborders)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    load()
  }, [load])

  const openCreate = () => {
    setEditing(null)
    setFormOpen(true)
  }

  const openEdit = (product) => {
    setEditing(product)
    setFormOpen(true)
  }

  const handleSaved = (saved) => {
    setProducts((previous) =>
      editing ? previous.map((item) => (item.id === saved.id ? saved : item)) : [saved, ...previous]
    )
    setFormOpen(false)
    setEditing(null)
  }

  const handleDeactivate = async (product) => {
    setActionError('')
    if (!window.confirm(`Désactiver « ${product.name} » ? Il ne sera plus visible au catalogue.`)) {
      return
    }
    setDeactivatingId(product.id)
    try {
      await apiFetch(`/api/products/${product.id}`, { method: 'DELETE', token })
      setProducts((previous) =>
        previous.map((item) => (item.id === product.id ? { ...item, is_active: false } : item))
      )
    } catch (err) {
      setActionError(err.message)
    } finally {
      setDeactivatingId(null)
    }
  }

  const handleAdvance = async (subId, status) => {
    setActionError('')
    setUpdatingId(subId)
    try {
      const updated = await apiFetch(`/api/suborders/${subId}/status`, {
        method: 'PATCH',
        token,
        body: { status },
      })
      setSuborders((previous) => previous.map((sub) => (sub.id === updated.id ? updated : sub)))
    } catch (err) {
      setActionError(err.message)
    } finally {
      setUpdatingId(null)
    }
  }

  const pendingCount = suborders.filter((sub) => sub.status === 'en_attente').length

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
            Tableau de bord producteur
          </h1>
          <p className="text-sm text-slate-500">
            Gérez votre catalogue et le suivi des sous-commandes qui vous concernent.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-50"
        >
          ↻ Actualiser
        </button>
      </div>

      <div className="flex gap-2 border-b border-slate-200">
        {[
          { value: 'products', label: `Mes produits (${products.length})` },
          { value: 'orders', label: `Commandes reçues (${suborders.length})` },
        ].map((item) => (
          <button
            key={item.value}
            type="button"
            onClick={() => setTab(item.value)}
            className={`-mb-px border-b-2 px-3.5 py-2.5 text-sm font-semibold transition-colors ${
              tab === item.value
                ? 'border-emerald-600 text-emerald-800'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            {item.label}
            {item.value === 'orders' && pendingCount > 0 && (
              <span className="ml-1.5 inline-flex min-w-5 items-center justify-center rounded-full bg-amber-500 px-1.5 py-0.5 text-[11px] font-bold text-white">
                {pendingCount}
              </span>
            )}
          </button>
        ))}
      </div>

      <Alert variant="error">{error}</Alert>
      <Alert variant="warning">{actionError}</Alert>

      {loading ? (
        <div className="flex items-center justify-center gap-3 py-16 text-slate-500">
          <Spinner /> Chargement du tableau de bord…
        </div>
      ) : tab === 'products' ? (
        <div className="space-y-5">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={openCreate}
              className="rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
            >
              + Ajouter un produit
            </button>
          </div>

          {formOpen && (
            <ProductForm
              key={editing?.id ?? 'new'}
              product={editing}
              token={token}
              onSaved={handleSaved}
              onCancel={() => {
                setFormOpen(false)
                setEditing(null)
              }}
            />
          )}

          {products.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
              <p className="text-4xl" aria-hidden="true">
                🌱
              </p>
              <h2 className="mt-3 text-lg font-bold text-slate-800">Aucun produit publié</h2>
              <p className="mt-1 text-sm text-slate-500">
                Ajoutez votre premier produit pour apparaître sur le catalogue.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {products.map((product) => (
                <article
                  key={product.id}
                  className={`flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center ${
                    !product.is_active ? 'opacity-65' : ''
                  }`}
                >
                  <div className="flex min-w-0 flex-1 items-start gap-3">
                    <span
                      className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-2xl"
                      aria-hidden="true"
                    >
                      {productEmoji(product.name, product.category)}
                    </span>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <h3 className="font-bold text-slate-900">{product.name}</h3>
                        {product.is_anti_waste && (
                          <Badge variant="orange">♻️ Anti-gaspi -{product.discount_percent}%</Badge>
                        )}
                        {product.is_in_season && <Badge variant="green">🌿 De saison</Badge>}
                        {!product.is_active && <Badge variant="rose">Désactivé</Badge>}
                      </div>
                      <p className="text-xs text-slate-500">
                        {CATEGORY_LABELS[product.category] || product.category} ·{' '}
                        {product.unit_type === 'poids' ? 'Au poids' : "À l'unité"} · Stock :{' '}
                        {formatQty(product.stock, product.unit_type)}
                        {product.is_fresh && product.harvest_date
                          ? ` · Récolte : ${formatDate(product.harvest_date)}`
                          : ''}
                      </p>
                    </div>
                  </div>

                  <div className="text-left sm:text-right">
                    <p className="text-base font-extrabold text-slate-900">
                      {formatDA(product.final_price)}{' '}
                      <span className="text-xs font-normal text-slate-500">
                        {unitLabel(product.unit_type)}
                      </span>
                    </p>
                    {product.is_anti_waste && (
                      <p className="text-xs text-slate-400 line-through">
                        {formatDA(product.price_per_unit)}
                      </p>
                    )}
                  </div>

                  <div className="flex gap-2 sm:ml-2">
                    <button
                      type="button"
                      onClick={() => openEdit(product)}
                      className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:border-emerald-300 hover:text-emerald-800"
                    >
                      Modifier
                    </button>
                    {product.is_active && (
                      <button
                        type="button"
                        onClick={() => handleDeactivate(product)}
                        disabled={deactivatingId === product.id}
                        className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-700 disabled:opacity-50"
                      >
                        {deactivatingId === product.id ? '…' : 'Désactiver'}
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          {suborders.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
              <p className="text-4xl" aria-hidden="true">
                📦
              </p>
              <h2 className="mt-3 text-lg font-bold text-slate-800">Aucune sous-commande reçue</h2>
              <p className="mt-1 text-sm text-slate-500">
                Les commandes contenant vos produits apparaîtront ici automatiquement.
              </p>
            </div>
          ) : (
            suborders.map((sub) => (
              <article
                key={sub.id}
                className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
              >
                <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 bg-slate-50/60 px-5 py-3.5">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-bold text-slate-900">{sub.order_reference}</h3>
                      <StatusBadge status={sub.status} />
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      Client : <span className="font-medium text-slate-700">{sub.client_name}</span>{' '}
                      · {formatDate(sub.created_at)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-base font-extrabold text-slate-900">{formatDA(sub.total)}</p>
                    {Number(sub.total_discount) > 0 && (
                      <p className="text-xs font-medium text-orange-700">
                        dont -{formatDA(sub.total_discount)} anti-gaspi
                      </p>
                    )}
                  </div>
                </header>

                <div className="space-y-4 px-5 py-4">
                  <ul className="space-y-2 text-sm">
                    {sub.items.map((item, index) => (
                      <li
                        key={`${sub.id}-${item.product_id ?? index}`}
                        className="flex items-start justify-between gap-3"
                      >
                        <div>
                          <p className="font-medium text-slate-800">{item.product_name}</p>
                          <p className="text-xs text-slate-500">
                            {formatQty(item.quantity, item.unit_type)} ×{' '}
                            {formatDA(item.final_unit_price)} {unitLabel(item.unit_type)}
                            {item.discount_percent > 0 && (
                              <span className="ml-1.5 font-semibold text-orange-700">
                                (-{item.discount_percent}% anti-gaspi)
                              </span>
                            )}
                          </p>
                        </div>
                        <span className="font-semibold text-slate-800">
                          {formatDA(item.line_total)}
                        </span>
                      </li>
                    ))}
                  </ul>

                  {sub.next_statuses.length > 0 && (
                    <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-3">
                      {sub.next_statuses.map((status) => (
                        <button
                          key={status}
                          type="button"
                          disabled={updatingId === sub.id}
                          onClick={() => handleAdvance(sub.id, status)}
                          className={`flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-semibold transition-colors disabled:opacity-50 ${
                            status === 'acceptee'
                              ? 'bg-emerald-600 text-white hover:bg-emerald-700'
                              : status === 'refusee'
                                ? 'border border-rose-200 bg-white text-rose-700 hover:bg-rose-50'
                                : 'bg-slate-900 text-white hover:bg-slate-800'
                          }`}
                        >
                          {updatingId === sub.id && <Spinner className="h-4 w-4" />}
                          {ACTION_LABELS[status] || status}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </article>
            ))
          )}
        </div>
      )}
    </div>
  )
}
