import { Link, useLocation } from 'react-router-dom'
import Alert from '../components/Alert'
import OrderTimeline from '../components/OrderTimeline'
import { formatPrice, formatQuantity } from '../lib/format'
import { useAuthStore } from '../store/auth'
import { STATUS, useOrderStore } from '../store/orders'

const ACTIONS = {
  acceptee: 'Accepter',
  refusee: 'Refuser',
  en_preparation: 'Préparer',
  prete: 'Marquer prête',
  livree: 'Marquer livrée',
}

export default function Orders() {
  const user = useAuthStore((state) => state.user)
  const subOrders = useOrderStore((state) => state.subOrders)
  const move = useOrderStore((state) => state.move)
  const confirmation = useLocation().state?.confirmation
  const isProducer = user.role === 'producteur'
  const visible = subOrders.filter((order) =>
    isProducer ? order.producerId === user.id : order.clientId === user.id,
  )

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-bold text-stone-900">
        {isProducer ? 'Commandes reçues' : 'Mes commandes'}
      </h1>
      <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900">
        Mode démo : ces commandes restent dans ce navigateur.
      </p>
      {confirmation && (
        <Alert type="success" title="Commande confirmée (démo)" className="mt-4">
          {confirmation.reference} · total {formatPrice(confirmation.total)}
        </Alert>
      )}
      {visible.length === 0 && (
        <p className="mt-8 text-center text-stone-600">
          Aucune commande pour le moment.{' '}
          <Link to="/" className="font-semibold text-emerald-700 hover:underline">
            Voir le catalogue
          </Link>
        </p>
      )}
      <ul className="mt-5 space-y-4">
        {visible.map((order) => (
          <li key={order.id} className="rounded-2xl border border-stone-200 bg-white p-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-semibold text-stone-900">
                {order.reference} · {order.producer}
              </p>
              <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
                {STATUS[order.status].label}
              </span>
            </div>
            <OrderTimeline status={order.status} />
            <ul className="mt-2 text-sm text-stone-600">
              {order.lines.map((line) => (
                <li key={line.id} className="flex justify-between gap-3">
                  <span>
                    {line.name} × {formatQuantity(line.quantity, line.unitType)}
                  </span>
                  <span>{formatPrice(line.price * line.quantity)}</span>
                </li>
              ))}
            </ul>
            <p className="mt-2 border-t border-stone-100 pt-2 text-right font-semibold">
              {formatPrice(order.total)}
            </p>
            {isProducer && (
              <div className="mt-2 flex justify-end gap-2">
                {STATUS[order.status].next.map((status) => (
                  <button
                    key={status}
                    type="button"
                    onClick={() => {
                      if (status !== 'refusee' || window.confirm('Refuser cette commande ?')) {
                        move(order.id, status)
                      }
                    }}
                    className="rounded-lg border border-emerald-600 px-3 py-1.5 text-sm font-semibold text-emerald-700 hover:bg-emerald-50"
                  >
                    {ACTIONS[status]}
                  </button>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
      {subOrders.length > 0 && (
        <button
          type="button"
          onClick={() =>
            window.confirm('Effacer toutes les commandes de démo ?') &&
            useOrderStore.setState({ subOrders: [] })
          }
          className="mt-6 text-sm text-stone-500 hover:underline"
        >
          Réinitialiser la démo
        </button>
      )}
    </div>
  )
}
