import { create } from 'zustand'
import { apiFetch } from '../api/client'

const STORAGE_KEY = 'panierlocal.auth'

function loadSavedAuth() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {}
  } catch {
    return {}
  }
}

function persist(token, user) {
  if (token && user) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ token, user }))
  } else {
    localStorage.removeItem(STORAGE_KEY)
  }
}

const saved = loadSavedAuth()

export const useAuth = create((set) => ({
  token: saved.token || null,
  user: saved.user || null,

  login: async (email, password) => {
    const data = await apiFetch('/api/auth/login', {
      method: 'POST',
      body: { email, password },
    })
    persist(data.access_token, data.user)
    set({ token: data.access_token, user: data.user })
    return data.user
  },

  register: async (payload) => {
    const data = await apiFetch('/api/auth/register', { method: 'POST', body: payload })
    persist(data.access_token, data.user)
    set({ token: data.access_token, user: data.user })
    return data.user
  },

  logout: () => {
    persist(null, null)
    set({ token: null, user: null })
  },
}))
