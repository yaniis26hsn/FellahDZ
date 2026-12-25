import { CATEGORY_LABELS, formatQuantity, formatUnitPrice } from '../lib/format'

const CATEGORY_STYLES = {
  fruits: 'bg-orange-50 text-orange-800 ring-orange-200',
  legumes: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  autres: 'bg-amber-50 text-amber-800 ring-amber-200',
}

export default function ProductCard({ product }) {
  const outOfStock = Number(product.stock) <= 0
  const categoryStyle =
    CATEGORY_STYLES[product.category] || 'bg-stone-100 text-stone-700 ring-stone-200'
  const producerLabel = product.farm_name || product.producer_name

  return (
    <article className="flex h-full flex-col overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm transition duration-200 hover:-translate-y-0.5 hover:shadow-md">
      <div className="flex items-start justify-between gap-2 border-b border-stone-100 bg-gradient-to-br from-emerald-50 via-white to-amber-50 px-4 py-3">
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${categoryStyle}`}
        >
          {CATEGORY_LABELS[product.category] || product.category}
        </span>
        <div className="flex flex-wrap justify-end gap-1.5">
          {product.is_fresh && (
            <span className="rounded-full bg-white px-2.5 py-1 text-xs font-medium text-emerald-700 ring-1 ring-inset ring-emerald-200">
              Frais
            </span>
          )}
          {outOfStock && (
            <span className="rounded-full bg-red-50 px-2.5 py-1 text-xs font-medium text-red-700 ring-1 ring-inset ring-red-200">
              Rupture
            </span>
          )}
        </div>
      </div>

      <div className="flex flex-1 flex-col p-4">
        <h3 className="text-base font-semibold leading-snug text-stone-900">{product.name}</h3>
        <p className="mt-1 line-clamp-2 min-h-10 text-sm leading-5 text-stone-600">
          {product.description || 'Aucune description fournie.'}
        </p>

        <div className="mt-4 flex items-baseline justify-between gap-3">
          <p className="text-lg font-bold text-emerald-800">
            {formatUnitPrice(product.price_per_unit, product.unit_type)}
          </p>
        </div>
        <p className={`mt-1 text-xs ${outOfStock ? 'font-medium text-red-700' : 'text-stone-500'}`}>
          Stock : {formatQuantity(product.stock, product.unit_type)}
        </p>

        <div className="mt-4 flex items-center gap-2 border-t border-stone-100 pt-3 text-xs text-stone-600">
          <span aria-hidden="true">🌱</span>
          <span className="min-w-0">
            <span className="block truncate font-medium text-stone-800">{producerLabel}</span>
            {product.farm_name && (
              <span className="block truncate text-stone-500">{product.producer_name}</span>
            )}
          </span>
        </div>
      </div>
    </article>
  )
}
