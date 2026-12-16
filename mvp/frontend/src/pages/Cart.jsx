import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Alert from '../components/Alert'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'
import { useCart } from '../store/cart'
import { formatDA, unitLabel } from '../lib/format'
import { productEmoji } from '../lib/products'

function CartLine({ line, busy, onUpdate, onRemove }) {
  const [quantity, setQuantity] = useState(String(Number(line.quantity)))
  const [localError, setLocalError] = useState('')

  useEffect(() => {
    setQuantity(String(Number(line.quantity)))
  }, [line.quantity])

  const commit = async () => {
    setLocalError('')
    const parsed = Number(quantity.replace(',', '.'))
    if (!Number.isFinite(parsed) || parsed <= 0) {
      setLocalError('Quantité invalide.')
      setQuantity(String(Number(line.quantity)))
      return
    }
    if (line.unit_type === 'unite' && !Number.isInteger(parsed)) {
      setLocalError('Produit vendu à l’unité : nombre entier requis.')
      setQuantity(String(Number(line.quantity)))
      return
    }
    if (Math.abs(parsed - Number(line.quantity)) < 1e-9) return
    const ok = await onUpdate(line.item_id, parsed)
    if (!ok) setQuantity(String(Number(line.quantity)))
  }

  return (
    <li
      className={`flex flex-col gap-3 py-4 sm:flex-row sm:items-center ${!line.is_active ? 'opacity-60' : ''}`}
    >
      <div className="flex min-w-0 flex-1 items-start gap-3">
        <span
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-2xl"
          aria-hidden="true"
        >
          {productEmoji(line.product_name, line.category)}
        </span>
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-1.5">
            <p className="font-semibold text-slate-900">{line.product_name}</p>
            {line.is_anti_waste && <Badge variant="orange">♻️ -{line.discount_percent}%</Badge>}
            {!line.is_active && <Badge variant="rose">Indisponible</Badge>}
          </div>
          <p className="text-xs text-slate-500">
            {formatDA(line.final_unit_price)} {unitLabel(line.unit_type)}
            {line.is_anti_waste && (
              <span className="ml-1.5 text-slate-400 line-through">
                {formatDA(line.unit_price)}
              </span>
            )}
          </p>
          {localError && <p className="mt-1 text-xs font-medium text-rose-600">{localError}</p>}
        </div>
      </div>

      <div className="flex items-center justify-between gap-4 sm:justify-end">
        <div className="flex items-center gap-2">
          <label className="flex items-center gap-1.5">
            <span className="sr-only">Quantité pour {line.product_name}</span>
            <input
              type="number"
              min={line.unit_type === 'unite' ? 1 : 0.001}
              step={line.unit_type === 'unite' ? 1 : 'any'}
              value={quantity}
              disabled={busy}
              onChange={(event) => setQuantity(event.target.value)}
              onBlur={commit}
              onKeyDown={(event) => {
                if (event.key === 'Enter') event.currentTarget.blur()
              }}
              className="w-20 rounded-lg border border-slate-200 px-2.5 py-1.5 text-right text-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
            />
            <span className="text-xs text-slate-500">
              {line.unit_type === 'poids' ? 'kg' : 'unité(s)'}
            </span>
          </label>
          <button
            type="button"
            onClick={() => onRemove(line.item_id)}
            disabled={busy}
            className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-500 transition-colors hover:border-rose-200 hover:bg-rose-50 hover:text-rose-700 disabled:opacity-50"
          >
            Retirer
          </button>
        </div>
        <p className="w-28 text-right text-sm font-bold text-slate-900">
          {formatDA(line.line_total)}
        </p>
      </div>
    </li>
  )
}

export default function Cart() {
  const cart = useCart((state) => state.cart)
  const loading = useCart((state) => state.loading)
  const refresh = useCart((state) => state.refresh)
  const updateItem = useCart((state) => state.updateItem)
  const removeItem = useCart((state) => state.removeItem)
  const checkout = useCart((state) => state.checkout)
  const navigate = useNavigate()

  const [error, setError] = useState('')
  const [busyItemId, setBusyItemId] = useState(null)
  const [checkingOut, setCheckingOut] = useState(false)

  useEffect(() => {
    refresh()
  }, [refresh])

  const handleUpdate = async (itemId, quantity) => {
    setError('')
    setBusyItemId(itemId)
    try {
      await updateItem(itemId, quantity)
      return true
    } catch (err) {
      setError(err.message)
      return false
    } finally {
      setBusyItemId(null)
    }
  }

  const handleRemove = async (itemId) => {
    setError('')
    setBusyItemId(itemId)
    try {
      await removeItem(itemId)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyItemId(null)
    }
  }

  const handleCheckout = async () => {
    setError('')
    setCheckingOut(true)
    try {
      const order = await checkout()
      navigate('/commandes', { state: { justOrdered: order.reference } })
    } catch (err) {
      setError(err.message)
      await refresh()
    } finally {
      setCheckingOut(false)
    }
  }

  if (loading && !cart) {
    return (
      <div className="flex items-center justify-center gap-3 py-20 text-slate-500">
        <Spinner /> Chargement du panier…
      </div>
    )
  }

  const isEmpty = !cart || cart.item_count === 0

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">Mon panier</h1>
          <p className="text-sm text-slate-500">
            Un panier unique, plusieurs producteurs — chaque producteur reçoit sa propre
            sous-commande.
          </p>
        </div>
        <Link to="/" className="text-sm font-semibold text-emerald-700 hover:underline">
          ← Continuer mes achats
        </Link>
      </div>

      <Alert variant="error">{error}</Alert>

      {isEmpty ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
          <p className="text-5xl" aria-hidden="true">
            🧺
          </p>
          <h2 className="mt-3 text-lg font-bold text-slate-800">Votre panier est vide</h2>
          <p className="mt-1 text-sm text-slate-500">
            Parcourez le catalogue et ajoutez les produits de vos producteurs préférés.
          </p>
          <Link
            to="/"
            className="mt-5 inline-block rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            Découvrir les produits
          </Link>
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
          <div className="space-y-5">
            {cart.groups.map((group) => (
              <section
                key={group.producer_id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                  <div>
                    <p className="text-xs font-semibold tracking-wide text-slate-400 uppercase">
                      Producteur
                    </p>
                    <h2 className="text-base font-bold text-slate-900">
                      {group.farm_name || group.producer_name}
                    </h2>
                    <p className="text-xs text-slate-500">{group.producer_name}</p>
                  </div>
                  <Badge variant="sky">Sous-commande indépendante</Badge>
                </header>

                <ul className="divide-y divide-slate-100">
                  {group.lines.map((line) => (
                    <CartLine
                      key={line.item_id}
                      line={line}
                      busy={busyItemId === line.item_id}
                      onUpdate={handleUpdate}
                      onRemove={handleRemove}
                    />
                  ))}
                </ul>

                <footer className="mt-2 flex flex-wrap items-center justify-end gap-x-5 gap-y-1 border-t border-slate-100 pt-3 text-sm">
                  <span className="text-slate-500">
                    Sous-total :{' '}
                    <span className="font-medium text-slate-700">{formatDA(group.subtotal)}</span>
                  </span>
                  {Number(group.discount_total) > 0 && (
                    <span className="font-medium text-orange-700">
                      Remise anti-gaspi : -{formatDA(group.discount_total)}
                    </span>
                  )}
                  <span className="text-base font-extrabold text-slate-900">
                    {formatDA(group.total)}
                  </span>
                </footer>
              </section>
            ))}
          </div>

          <aside className="h-fit space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:sticky lg:top-24">
            <h2 className="text-base font-bold text-slate-900">Récapitulatif</h2>
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="text-slate-500">Articles</dt>
                <dd className="font-medium text-slate-800">{cart.item_count}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Sous-total</dt>
                <dd className="font-medium text-slate-800">{formatDA(cart.subtotal)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Remise anti-gaspi</dt>
                <dd
                  className={
                    Number(cart.discount_total) > 0
                      ? 'font-semibold text-orange-700'
                      : 'font-medium text-slate-800'
                  }
                >
                  {Number(cart.discount_total) > 0 ? `-${formatDA(cart.discount_total)}` : '—'}
                </dd>
              </div>
              <div className="flex justify-between border-t border-slate-100 pt-2 text-base">
                <dt className="font-bold text-slate-900">Total à payer</dt>
                <dd className="font-extrabold text-emerald-700">{formatDA(cart.total)}</dd>
              </div>
            </dl>

            <div className="rounded-xl bg-emerald-50 px-3.5 py-3 text-xs leading-relaxed text-emerald-900">
              À la validation, PanierLocal crée <strong>1 commande globale</strong> et{' '}
              <strong>
                {cart.groups.length} sous-commande{cart.groups.length > 1 ? 's' : ''} indépendante
                {cart.groups.length > 1 ? 's' : ''}
              </strong>{' '}
              (une par producteur).
            </div>

            <button
              type="button"
              onClick={handleCheckout}
              disabled={checkingOut}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-emerald-700 disabled:opacity-60"
            >
              {checkingOut && <Spinner className="h-4 w-4" />}
              Valider la commande
            </button>
          </aside>
        </div>
      )}
    </div>
  )
}
