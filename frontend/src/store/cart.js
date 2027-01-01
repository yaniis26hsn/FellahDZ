import { create } from 'zustand'
import { apiFetch } from '../api/client'
import { useAuthStore } from './auth'

export const stepFor = (unitType) => (unitType === 'unite' ? 1 : 0.5)

const toState = (cart) => ({
  total: Number(cart.total),
  discount: Number(cart.total_discount),
  items: cart.items.map((item) => ({
    id: item.id,
    product: item.product,
    quantity: Number(item.quantity),
    lineTotal: Number(item.line_total),
  })),
})

const EMPTY = { items: [], total: 0, discount: 0 }

export const useCartStore = create((set, get) => {
  // Envoie un changement puis relit le panier ; les erreurs vont dans la notification.
  async function change(request, notice = null) {
    try {
      await request()
      await get().load()
      set({ notice })
    } catch (error) {
      set({ notice: { error: error.message, at: Date.now() } })
    }
  }

  return {
    ...EMPTY,
    notice: null,
    async load() {
      set(toState(await apiFetch('/api/cart')))
    },
    add(product) {
      const body = { product_id: product.id, quantity: stepFor(product.unit_type) }
      return change(() => apiFetch('/api/cart/items', { method: 'POST', body }), {
        name: product.name,
        at: Date.now(),
      })
    },
    setQuantity(itemId, quantity) {
      const url = `/api/cart/items/${itemId}`
      return change(() =>
        quantity > 0
          ? apiFetch(url, { method: 'PATCH', body: { quantity } })
          : apiFetch(url, { method: 'DELETE' }),
      )
    },
    clear() {
      return change(() =>
        Promise.all(
          get().items.map((item) => apiFetch(`/api/cart/items/${item.id}`, { method: 'DELETE' })),
        ),
      )
    },
    reset: () => set(EMPTY),
  }
})

let currentUser = null
function syncUser({ user }) {
  const id = user?.id ?? null
  if (id === currentUser) return
  currentUser = id
  useCartStore.getState().reset()
  if (user?.role === 'client') {
    useCartStore
      .getState()
      .load()
      .catch(() => {})
  }
}
syncUser(useAuthStore.getState())
useAuthStore.subscribe(syncUser)
