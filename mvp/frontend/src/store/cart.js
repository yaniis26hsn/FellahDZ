import { create } from 'zustand'
import { apiFetch } from '../api/client'
import { useAuth } from './auth'

export const useCart = create((set) => ({
  cart: null,
  loading: false,
  error: null,

  refresh: async () => {
    const { token, user } = useAuth.getState()
    if (!token || user?.role !== 'client') {
      set({ cart: null, error: null })
      return null
    }
    set({ loading: true })
    try {
      const cart = await apiFetch('/api/cart', { token })
      set({ cart, error: null })
      return cart
    } catch (error) {
      set({ error: error.message })
      return null
    } finally {
      set({ loading: false })
    }
  },

  addItem: async (productId, quantity) => {
    const { token } = useAuth.getState()
    const cart = await apiFetch('/api/cart/items', {
      method: 'POST',
      token,
      body: { product_id: productId, quantity: String(quantity) },
    })
    set({ cart, error: null })
    return cart
  },

  updateItem: async (itemId, quantity) => {
    const { token } = useAuth.getState()
    const cart = await apiFetch(`/api/cart/items/${itemId}`, {
      method: 'PATCH',
      token,
      body: { quantity: String(quantity) },
    })
    set({ cart, error: null })
    return cart
  },

  removeItem: async (itemId) => {
    const { token } = useAuth.getState()
    const cart = await apiFetch(`/api/cart/items/${itemId}`, {
      method: 'DELETE',
      token,
    })
    set({ cart, error: null })
    return cart
  },

  checkout: async () => {
    const { token } = useAuth.getState()
    const order = await apiFetch('/api/orders', { method: 'POST', token })
    set({ cart: null, error: null })
    return order
  },

  clearLocal: () => set({ cart: null, error: null }),

  setError: (error) => set({ error }),
}))
