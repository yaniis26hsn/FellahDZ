import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiFetch } from '../api/client'
import Alert from '../components/Alert'
import Spinner from '../components/Spinner'
import { formatPrice, formatUnitPrice } from '../lib/format'
import { useAuthStore } from '../store/auth'
import { stepFor, useCartStore } from '../store/cart'

const ROUND_BUTTON =
  'grid h-8 w-8 place-items-center rounded-lg border border-stone-300 bg-white font-semibold text-stone-700 transition hover:bg-stone-50 disabled:opacity-40'

function CartLine({ item: { id, product, quantity, lineTotal } }) {
  const setQuantity = useCartStore((state) => state.setQuantity)
  const step = stepFor(product.unit_type)

  return (
    <li className="flex flex-wrap items-center justify-between gap-3 py-3">
      <div>
        <p className="font-semibold text-stone-900">{product.name}</p>
        <p className="text-sm text-stone-500">
          {formatUnitPrice(product.final_unit_price, product.unit_type)}
          {Number(product.final_unit_price) < Number(product.price_per_unit) && (
            <del className="ml-2">{formatPrice(product.price_per_unit)}</del>
          )}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          className={ROUND_BUTTON}
          onClick={() => setQuantity(id, quantity - step)}
          aria-label={`Diminuer ${product.name}`}
        >
          −
        </button>
        <label className="flex items-center gap-1 text-sm">
          <input
            key={quantity}
            type="number"
            min="0"
            max={Number(product.stock)}
            step={product.unit_type === 'unite' ? 1 : 0.001}
            defaultValue={quantity}
            onBlur={(event) => {
              const value = Number(event.target.value)
              if (event.target.value === '' || Number.isNaN(value)) event.target.value = quantity
              else setQuantity(id, product.unit_type === 'unite' ? Math.floor(value) : value)
            }}
            onKeyDown={(event) => event.key === 'Enter' && event.target.blur()}
            className="w-20 rounded-lg border border-stone-300 bg-white px-2 py-1 text-center"
            aria-label={`Quantité de ${product.name}`}
          />
          {product.unit_type === 'unite' ? 'u.' : 'kg'}
        </label>
        <button
          type="button"
          className={ROUND_BUTTON}
          onClick={() => setQuantity(id, quantity + step)}
          disabled={quantity >= Number(product.stock)}
          aria-label={`Augmenter ${product.name}`}
        >
          +
        </button>
        <span className="min-w-28 text-right font-semibold">{formatPrice(lineTotal)}</span>
        <button
          type="button"
          className="text-sm text-red-700 hover:underline"
          onClick={() => setQuantity(id, 0)}
        >
          Retirer
        </button>
      </div>
    </li>
  )
}

export default function Cart() {
  const items = useCartStore((state) => state.items)
  const clear = useCartStore((state) => state.clear)
  const total = useCartStore((state) => state.total)
  const discount = useCartStore((state) => state.discount)
  const load = useCartStore((state) => state.load)
  const user = useAuthStore((state) => state.user)
  const navigate = useNavigate()
  const [sync, setSync] = useState('loading')
  const [error, setError] = useState('')
  const isClient = user?.role === 'client'

  useEffect(() => {
    if (!isClient) return
    load()
      .then(() => setSync('ok'))
      .catch(() => setSync('error'))
  }, [isClient, load])

  async function handleOrder() {
    setSync('sending')
    setError('')
    try {
      const order = await apiFetch('/api/orders', { method: 'POST' })
      await load()
      const confirmation = { reference: order.reference, total: order.total_amount }
      navigate('/commandes', { state: { confirmation } })
    } catch (err) {
      setError(err.message)
      setSync('ok')
    }
  }

  if (items.length === 0) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <p className="text-4xl" aria-hidden="true">
          🧺
        </p>
        <h1 className="mt-3 text-xl font-bold text-stone-900">Votre panier est vide</h1>
        <Link
          to="/"
          className="mt-5 inline-block rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
        >
          Voir le catalogue
        </Link>
      </div>
    )
  }

  // Une section par producteur, comme les futures sous-commandes.
  const groups = Object.groupBy(items, (item) => item.product.producer_id)

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-bold text-stone-900">Mon panier</h1>
      {error && (
        <Alert type="error" className="mt-3">
          {error}
        </Alert>
      )}
      {sync === 'loading' && (
        <div className="mt-3">
          <Spinner size="sm" label="Vérification des prix et du stock…" />
        </div>
      )}
      {sync === 'error' && (
        <Alert type="error" className="mt-3">
          Impossible de vérifier les prix et le stock. Rechargez la page avant de commander.
        </Alert>
      )}
      {Object.entries(groups).map(([producerId, lines]) => (
        <section
          key={producerId}
          className="mt-5 rounded-2xl border border-stone-200 bg-white p-4 shadow-sm"
        >
          <h2 className="text-sm font-semibold text-emerald-700">
            {lines[0].product.farm_name || lines[0].product.producer_name}
          </h2>
          <ul className="divide-y divide-stone-100">
            {lines.map((item) => (
              <CartLine key={item.product.id} item={item} />
            ))}
          </ul>
          <p className="border-t border-stone-200 pt-3 text-right text-sm">
            Sous-total :{' '}
            <strong>{formatPrice(lines.reduce((sum, item) => sum + item.lineTotal, 0))}</strong>
          </p>
        </section>
      ))}
      <div className="mt-6 flex items-center justify-between">
        <button
          type="button"
          onClick={() => window.confirm('Vider tout le panier ?') && clear()}
          className="text-sm text-stone-600 hover:underline"
        >
          Vider le panier
        </button>
        <div className="text-right">
          {discount > 0 && (
            <p className="text-sm font-medium text-emerald-700">
              Vous économisez {formatPrice(discount)}
            </p>
          )}
          <p className="text-lg font-bold">Total : {formatPrice(total)}</p>
        </div>
      </div>
      <div className="mt-3 text-right">
        <button
          type="button"
          onClick={handleOrder}
          disabled={sync !== 'ok'}
          className="rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
        >
          {sync === 'sending' ? 'Envoi…' : 'Commander'}
        </button>
      </div>
    </div>
  )
}
