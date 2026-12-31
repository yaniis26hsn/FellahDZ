import { create } from 'zustand'
import { persist } from 'zustand/middleware'

// Panier local en attendant l'API panier du backend.
export const stepFor = (unitType) => (unitType === 'unite' ? 1 : 0.5)

function clamp(quantity, product) {
  const max = Number(product.stock)
  return Math.round(Math.min(Math.max(quantity, 0), max) * 1000) / 1000
}

export const useCartStore = create(
  persist(
    (set) => ({
      items: [],
      add(product) {
        set(({ items }) => {
          const found = items.find((item) => item.product.id === product.id)
          const quantity = clamp((found?.quantity ?? 0) + stepFor(product.unit_type), product)
          if (quantity <= 0) return { items }
          const next = { product, quantity }
          return {
            items: found ? items.map((item) => (item === found ? next : item)) : [...items, next],
          }
        })
      },
      setQuantity(id, quantity) {
        set(({ items }) => ({
          items: items
            .map((item) =>
              item.product.id === id ? { ...item, quantity: clamp(quantity, item.product) } : item,
            )
            .filter((item) => item.quantity > 0),
        }))
      },
      clear: () => set({ items: [] }),
    }),
    { name: 'panierlocal-cart' },
  ),
)

export const priceOf = (product) => Number(product.final_unit_price ?? product.price_per_unit)

export const totalOf = (items) =>
  items.reduce((sum, item) => sum + priceOf(item.product) * item.quantity, 0)
