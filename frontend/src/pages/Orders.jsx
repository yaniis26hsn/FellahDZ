import { Link, useLocation } from 'react-router-dom'
import Alert from '../components/Alert'
import OrderTimeline from '../components/OrderTimeline'
import { useCallback, useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import Spinner from '../components/Spinner'
import { formatPrice, formatQuantity } from '../lib/format'
import { useAuthStore } from '../store/auth'
import { STATUS } from '../store/orders'

const ACTIONS = {
  acceptee: 'Accepter',
  refusee: 'Refuser',
  en_preparation: 'Préparer',
  prete: 'Marquer prête',
  livree: 'Marquer livrée',
}

export default function Orders() {
  const user = useAuthStore((state) => state.user)
  const isProducer = user.role === 'producteur'
  const [visible, setVisible] = useState(null)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('')
  const shown = visible?.filter((order) => !filter || order.status === filter)

  const load = useCallback(async () => {
    const data = await apiFetch(isProducer ? '/api/suborders' : '/api/orders')
    setVisible(isProducer ? data.items : data.items.flatMap((order) => order.sub_orders))
  }, [isProducer])

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [load])

  async function move(id, status) {
    setError('')
    try {
      await apiFetch(`/api/suborders/${id}/status`, { method: 'PATCH', body: { status } })
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const confirmation = useLocation().state?.confirmation

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-bold text-stone-900">
        {isProducer ? 'Commandes reçues' : 'Mes commandes'}
      </h1>
      {error && (
        <Alert type="error" className="mt-4">
          {error}
        </Alert>
      )}
      {!visible && !error && (
        <div className="mt-6">
          <Spinner label="Chargement des commandes…" />
        </div>
      )}
      {confirmation && (
        <Alert type="success" title="Commande confirmée" className="mt-4">
          {confirmation.reference} · total {formatPrice(confirmation.total)}
        </Alert>
      )}
      {visible?.length === 0 && (
        <p className="mt-8 text-center text-stone-600">
          Aucune commande pour le moment.{' '}
          <Link to="/" className="font-semibold text-emerald-700 hover:underline">
            Voir le catalogue
          </Link>
        </p>
      )}
      {isProducer && visible?.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {['', ...Object.keys(STATUS)].map((key) => (
            <button
              key={key}
              type="button"
              onClick={() => setFilter(key)}
              aria-pressed={filter === key}
              className={`rounded-full border px-3 py-1 text-sm ${filter === key ? 'border-emerald-600 bg-emerald-600 text-white' : 'border-stone-300'}`}
            >
              {key ? STATUS[key].label : 'Toutes'} (
              {visible.filter((order) => !key || order.status === key).length})
            </button>
          ))}
        </div>
      )}
      <ul className="mt-5 space-y-4">
        {shown?.map((order) => (
          <li key={order.id} className="rounded-2xl border border-stone-200 bg-white p-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-semibold text-stone-900">
                {order.order_reference} · {order.farm_name || order.producer_name}
              </p>
              <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
                {STATUS[order.status].label}
              </span>
            </div>
            <OrderTimeline status={order.status} />
            <ul className="mt-2 text-sm text-stone-600">
              {order.items.map((line) => (
                <li key={line.id} className="flex justify-between gap-3">
                  <span>
                    {line.product_name} × {formatQuantity(line.quantity, line.unit_type)}
                  </span>
                  <span>{formatPrice(line.line_total)}</span>
                </li>
              ))}
            </ul>
            <p className="mt-2 border-t border-stone-100 pt-2 text-right font-semibold">
              {formatPrice(order.total)}
            </p>
            {Number(order.total_discount) > 0 && (
              <p className="text-right text-sm text-emerald-700">
                Économie anti-gaspi : {formatPrice(order.total_discount)}
              </p>
            )}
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
    </div>
  )
}
