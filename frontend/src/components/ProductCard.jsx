import Icon from './Icon'
import { CATEGORY_LABELS, formatPrice, formatQuantity, formatUnitPrice } from '../lib/format'

const BADGE_CLASS = 'rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset'

const BAND_STYLES = {
  fruits: 'from-orange-200 to-amber-100 text-orange-800',
  legumes: 'from-emerald-200 to-emerald-50 text-emerald-800',
  autres: 'from-amber-200 to-orange-50 text-amber-800',
}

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
  // Les deux champs viennent de l'API : sans eux, on garde le prix normal.
  const hasDiscount = product.discount_percent > 0 && product.final_unit_price != null
  const displayPrice = hasDiscount ? product.final_unit_price : product.price_per_unit

  return (
    <article className="flex h-full flex-col overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm transition duration-200 hover:-translate-y-0.5 hover:shadow-md">
      <div
        className={`relative flex h-28 items-start justify-between gap-2 bg-gradient-to-br px-4 py-3 ${BAND_STYLES[product.category] || BAND_STYLES.autres}`}
      >
        <Icon name={product.category} className="absolute right-4 bottom-2 h-16 w-16 opacity-40" />
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${categoryStyle}`}
        >
          {CATEGORY_LABELS[product.category] || product.category}
        </span>
        <div className="flex flex-wrap justify-end gap-1.5">
          {product.is_fresh && (
            <span className={`${BADGE_CLASS} bg-white text-emerald-700 ring-emerald-200`}>
              Frais
            </span>
          )}
          {product.is_seasonal && (
            <span className={`${BADGE_CLASS} bg-emerald-50 text-emerald-800 ring-emerald-200`}>
              De saison
            </span>
          )}
          {hasDiscount && (
            <span className={`${BADGE_CLASS} bg-amber-100 text-amber-900 ring-amber-300`}>
              Anti-gaspi −{product.discount_percent} %
            </span>
          )}
          {outOfStock && (
            <span className={`${BADGE_CLASS} bg-red-50 text-red-700 ring-red-200`}>Rupture</span>
          )}
        </div>
      </div>

      <div className="flex flex-1 flex-col p-4">
        <h3 className="text-base font-semibold leading-snug text-stone-900">{product.name}</h3>
        <p className="mt-1 line-clamp-2 min-h-10 text-sm leading-5 text-stone-600">
          {product.description || 'Aucune description fournie.'}
        </p>

        <div className="mt-4 flex flex-wrap items-baseline gap-x-2">
          <p className="text-lg font-bold text-emerald-800">
            {formatUnitPrice(displayPrice, product.unit_type)}
          </p>
          {hasDiscount && (
            <p className="text-sm text-stone-500">
              <span className="sr-only">Ancien prix : </span>
              <del>{formatPrice(product.price_per_unit)}</del>
            </p>
          )}
        </div>
        <p className={`mt-1 text-xs ${outOfStock ? 'font-medium text-red-700' : 'text-stone-500'}`}>
          Stock : {formatQuantity(product.stock, product.unit_type)}
        </p>

        <div className="mt-4 flex items-center gap-2 border-t border-stone-100 pt-3 text-xs text-stone-600">
          <Icon name="legumes" className="h-4 w-4 shrink-0 text-emerald-600" />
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
