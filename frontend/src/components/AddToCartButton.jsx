import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import { useCartStore } from '../store/cart'
import { formatQuantity } from '../lib/format'

export default function AddToCartButton({ product }) {
  const role = useAuthStore((state) => state.user?.role)
  const navigate = useNavigate()
  const add = useCartStore((state) => state.add)
  const quantity = useCartStore(
    (state) => state.items.find((item) => item.product.id === product.id)?.quantity ?? 0,
  )
  if (role === 'producteur') return null

  const stock = Number(product.stock)
  const full = quantity >= stock

  return (
    <button
      type="button"
      onClick={() => (role === 'client' ? add(product) : navigate('/login'))}
      disabled={full}
      className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-stone-300"
    >
      {stock <= 0 ? 'Indisponible' : full ? 'Stock maximum atteint' : 'Ajouter au panier'}
      {quantity > 0 && ` · ${formatQuantity(quantity, product.unit_type)}`}
    </button>
  )
}
