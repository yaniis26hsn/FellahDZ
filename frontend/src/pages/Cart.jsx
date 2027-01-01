import { Link, useNavigate } from 'react-router-dom'
import { formatPrice, formatQuantity, formatUnitPrice } from '../lib/format'
import { useAuthStore } from '../store/auth'
import { useOrderStore } from '../store/orders'
import { priceOf, stepFor, totalOf, useCartStore } from '../store/cart'

const ROUND_BUTTON =
  'grid h-8 w-8 place-items-center rounded-lg border border-stone-300 bg-white font-semibold text-stone-700 transition hover:bg-stone-50 disabled:opacity-40'

function CartLine({ item: { product, quantity } }) {
  const setQuantity = useCartStore((state) => state.setQuantity)
  const step = stepFor(product.unit_type)

  return (
    <li className="flex flex-wrap items-center justify-between gap-3 py-3">
      <div>
        <p className="font-semibold text-stone-900">{product.name}</p>
        <p className="text-sm text-stone-500">
          {formatUnitPrice(priceOf(product), product.unit_type)}
        </p>
      </div>
      <div className="flex items-center gap-2">
        <button
          type="button"
          className={ROUND_BUTTON}
          onClick={() => setQuantity(product.id, quantity - step)}
          aria-label={`Diminuer ${product.name}`}
        >
          −
        </button>
        <span className="min-w-20 text-center text-sm" aria-live="polite">
          {formatQuantity(quantity, product.unit_type)}
        </span>
        <button
          type="button"
          className={ROUND_BUTTON}
          onClick={() => setQuantity(product.id, quantity + step)}
          disabled={quantity >= Number(product.stock)}
          aria-label={`Augmenter ${product.name}`}
        >
          +
        </button>
        <span className="min-w-28 text-right font-semibold">
          {formatPrice(priceOf(product) * quantity)}
        </span>
        <button
          type="button"
          className="text-sm text-red-700 hover:underline"
          onClick={() => setQuantity(product.id, 0)}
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
  const user = useAuthStore((state) => state.user)
  const checkout = useOrderStore((state) => state.checkout)
  const navigate = useNavigate()

  function handleOrder() {
    if (!user) return navigate('/login', { state: { from: '/panier' } })
    checkout(items, user.id)
    clear()
    navigate('/commandes')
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
            Sous-total : <strong>{formatPrice(totalOf(lines))}</strong>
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
        <p className="text-lg font-bold">Total : {formatPrice(totalOf(items))}</p>
      </div>
      <div className="mt-3 text-right">
        <button
          type="button"
          onClick={handleOrder}
          className="rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700"
        >
          {user ? 'Commander (démo)' : 'Se connecter pour commander'}
        </button>
      </div>
    </div>
  )
}
