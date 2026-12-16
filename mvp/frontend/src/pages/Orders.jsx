import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import Alert from '../components/Alert'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'
import StatusBadge from '../components/StatusBadge'
import { apiFetch } from '../api/client'
import { useAuth } from '../store/auth'
import { formatDA, formatDate, formatQty, unitLabel } from '../lib/format'
import { productEmoji } from '../lib/products'

export default function Orders() {
  const token = useAuth((state) => state.token)
  const location = useLocation()
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await apiFetch('/api/orders', { token })
      setOrders(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    load()
  }, [load])

  const justOrdered = location.state?.justOrdered

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">Mes commandes</h1>
          <p className="text-sm text-slate-500">
            Vos commandes globales et leur ventilation par producteur.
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

      {justOrdered && (
        <Alert variant="success">
          Commande <strong>{justOrdered}</strong> validée avec succès ! Chaque producteur va traiter
          sa propre sous-commande.
        </Alert>
      )}

      <Alert variant="error">{error}</Alert>

      {loading ? (
        <div className="flex items-center justify-center gap-3 py-16 text-slate-500">
          <Spinner /> Chargement des commandes…
        </div>
      ) : orders.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
          <p className="text-5xl" aria-hidden="true">
            📦
          </p>
          <h2 className="mt-3 text-lg font-bold text-slate-800">Aucune commande pour le moment</h2>
          <p className="mt-1 text-sm text-slate-500">
            Remplissez votre panier multi-producteurs pour passer votre première commande.
          </p>
          <Link
            to="/"
            className="mt-5 inline-block rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            Découvrir les produits
          </Link>
        </div>
      ) : (
        <div className="space-y-5">
          {orders.map((order) => (
            <article
              key={order.id}
              className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
            >
              <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 bg-slate-50/60 px-5 py-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-base font-extrabold text-slate-900">{order.reference}</h2>
                    <StatusBadge status={order.status} />
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Passée le {formatDate(order.created_at)} · {order.sub_orders.length}{' '}
                    sous-commande{order.sub_orders.length > 1 ? 's' : ''}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-lg font-extrabold text-emerald-700">
                    {formatDA(order.total_amount)}
                  </p>
                  {Number(order.total_discount) > 0 && (
                    <p className="text-xs font-medium text-orange-700">
                      dont -{formatDA(order.total_discount)} anti-gaspi
                    </p>
                  )}
                </div>
              </header>

              <div className="divide-y divide-slate-100">
                {order.sub_orders.map((sub) => (
                  <section key={sub.id} className="space-y-3 px-5 py-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant="slate">🌱 {sub.farm_name || sub.producer_name}</Badge>
                        <StatusBadge status={sub.status} />
                      </div>
                      <span className="text-sm font-bold text-slate-900">
                        {formatDA(sub.total)}
                      </span>
                    </div>

                    <ul className="space-y-1.5 text-sm">
                      {sub.items.map((item, index) => (
                        <li
                          key={`${sub.id}-${item.product_id ?? index}`}
                          className="flex items-start justify-between gap-3"
                        >
                          <div className="flex items-start gap-2">
                            <span aria-hidden="true">
                              {productEmoji(item.product_name, 'autres')}
                            </span>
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
                          </div>
                          <span className="font-semibold text-slate-800">
                            {formatDA(item.line_total)}
                          </span>
                        </li>
                      ))}
                    </ul>

                    <p className="text-xs text-slate-400">
                      {sub.status === 'en_attente' && 'En attente de confirmation du producteur.'}
                      {sub.status === 'acceptee' && 'Commande acceptée par le producteur.'}
                      {sub.status === 'en_preparation' && 'Le producteur prépare votre commande.'}
                      {sub.status === 'prete' && 'Commande prête à être récupérée / livrée.'}
                      {sub.status === 'livree' && 'Sous-commande livrée.'}
                      {sub.status === 'refusee' && 'Sous-commande refusée par le producteur.'}
                    </p>
                  </section>
                ))}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
