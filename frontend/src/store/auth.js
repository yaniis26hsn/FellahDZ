import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { apiFetch, setAuthToken } from '../api/client'

/**
 * Authentication store.
 * The JWT and public user profile are persisted in localStorage for the MVP.
 */
export const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user: null,

      async login(credentials) {
        const data = await apiFetch('/api/auth/login', {
          method: 'POST',
          body: credentials,
          token: null,
        })
        setAuthToken(data.access_token)
        set({ token: data.access_token, user: data.user })
        return data.user
      },

      async register(payload) {
        const data = await apiFetch('/api/auth/register', {
          method: 'POST',
          body: payload,
          token: null,
        })
        setAuthToken(data.access_token)
        set({ token: data.access_token, user: data.user })
        return data.user
      },

      logout() {
        setAuthToken(null)
        set({ token: null, user: null })
      },

      async refreshMe() {
        const { token } = get()
        if (!token) return null
        try {
          const user = await apiFetch('/api/auth/me', { token })
          set({ user })
          return user
        } catch (error) {
          if (error?.status === 401) {
            setAuthToken(null)
            set({ token: null, user: null })
          }
          throw error
        }
      },
    }),
    {
      name: 'panierlocal-auth',
      partialize: (state) => ({ token: state.token, user: state.user }),
    },
  ),
)

// Keep the API client aligned with the session restored from localStorage.
setAuthToken(useAuthStore.getState().token)
