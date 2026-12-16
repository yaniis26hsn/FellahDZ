import { useState } from 'react'
import { Link } from 'react-router-dom'
import Badge from './Badge'
import Spinner from './Spinner'
import { formatDA, formatQty, unitLabel } from '../lib/format'
import { CATEGORY_LABELS, productEmoji } from '../lib/products'

export default function ProductCard({ product, canOrder, isLoggedIn, onAdd }) {
  const [adding, setAdding] = useState(false)
  const [justAdded, setJustAdded] = useState(false)

  const isOutOfStock = Number(product.stock) <= 0 || !product.is_active
  const emoji = productEmoji(product.name, product.category)

  const handleAdd = async () => {
    if (!onAdd || adding) return
    setAdding(true)
    try {
      const result = await onAdd(product)
      if (result !== false) {
        setJustAdded(true)
        setTimeout(() => setJustAdded(false), 1500)
      }
    } finally {
      setAdding(false)
    }
  }

  return (
    <article className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition-shadow hover:shadow-md">
      <div className="relative flex h-32 items-center justify-center bg-gradient-to-br from-emerald-50 via-lime-50 to-amber-50">
        <span className="text-6xl drop-shadow-sm" aria-hidden="true">
          {emoji}
        </span>
        <div className="absolute top-2.5 left-2.5 flex flex-wrap gap-1.5">
          {product.is_anti_waste && (
            <Badge variant="orange">♻️ Anti-gaspi -{product.discount_percent}%</Badge>
          )}
          {product.is_in_season && <Badge variant="green">🌿 De saison</Badge>}
        </div>
        <span className="absolute right-2.5 bottom-2.5 rounded-full bg-white/80 px-2 py-0.5 text-[11px] font-medium text-slate-600">
          {CATEGORY_LABELS[product.category] || product.category}
        </span>
      </div>

      <div className="flex flex-1 flex-col gap-2 p-4">
        <div>
          <h3 className="text-base font-bold text-slate-900">{product.name}</h3>
          <p className="text-xs font-medium text-emerald-700">
            {product.farm_name || product.producer_name}
          </p>
        </div>

        {product.description && (
          <p className="line-clamp-2 text-sm text-slate-500">{product.description}</p>
        )}

        <div className="mt-auto space-y-3 pt-2">
          <div className="flex items-baseline gap-2">
            <span className="text-xl font-extrabold text-slate-900">
              {formatDA(product.final_price)}
            </span>
            <span className="text-xs text-slate-500">{unitLabel(product.unit_type)}</span>
            {product.is_anti_waste && (
              <span className="text-xs text-slate-400 line-through">
                {formatDA(product.price_per_unit)}
              </span>
            )}
          </div>

          <p className="text-xs text-slate-500">
            {isOutOfStock ? (
              <span className="font-semibold text-rose-600">Rupture de stock</span>
            ) : (
              <>
                En stock :{' '}
                <span className="font-medium text-slate-700">
                  {formatQty(product.stock, product.unit_type)}
                </span>
              </>
            )}
          </p>

          {canOrder ? (
            <button
              type="button"
              onClick={handleAdd}
              disabled={isOutOfStock || adding}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-600 px-3 py-2 text-sm font-semibold text-white transition-colors hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"
            >
              {adding && <Spinner className="h-4 w-4" />}
              {justAdded
                ? 'Ajouté au panier ✓'
                : isOutOfStock
                  ? 'Indisponible'
                  : 'Ajouter au panier'}
            </button>
          ) : !isLoggedIn ? (
            <Link
              to="/login"
              className="block w-full rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-center text-sm font-semibold text-emerald-800 transition-colors hover:bg-emerald-100"
            >
              Se connecter pour commander
            </Link>
          ) : (
            <p className="rounded-xl bg-slate-50 px-3 py-2 text-center text-xs text-slate-500">
              Commandes réservées aux clients
            </p>
          )}
        </div>
      </div>
    </article>
  )
}
