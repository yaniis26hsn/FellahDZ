/**
 * Single HTTP entry point for the PanierLocal API.
 * - reads VITE_API_URL (fallback: http://localhost:8000)
 * - attaches the Bearer token when available
 * - normalizes FastAPI / network errors into ApiError with a French message
 */

export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')

let authToken = null

/** Keep the client token in sync with the Zustand auth store. */
export function setAuthToken(token) {
  authToken = token || null
}

export class ApiError extends Error {
  constructor(message, status = 0, details = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

const FIELD_LABELS = {
  email: 'Adresse email',
  password: 'Mot de passe',
  full_name: 'Nom complet',
  farm_name: "Nom de l'exploitation",
  role: 'Rôle',
  name: 'Nom du produit',
  description: 'Description',
  category: 'Catégorie',
  unit_type: 'Type de vente',
  price_per_unit: 'Prix unitaire',
  stock: 'Stock',
  is_fresh: 'Produit frais',
  harvest_date: 'Date de récolte',
  waste_threshold: 'Seuil anti-gaspi',
  is_active: 'Statut',
  q: 'Recherche',
  limit: 'Limite',
  offset: 'Décalage',
}

const STATUS_FALLBACKS = {
  400: 'Requête invalide.',
  401: 'Authentification requise.',
  403: 'Accès interdit.',
  404: 'Ressource introuvable.',
  409: 'Cette action entre en conflit avec une ressource existante.',
  422: 'Les données fournies sont invalides.',
}

function friendlyValidationMessage(item) {
  const loc = Array.isArray(item?.loc) ? item.loc : []
  const rawField = loc.length > 1 ? loc[loc.length - 1] : null
  const label = rawField ? FIELD_LABELS[rawField] || String(rawField) : 'Formulaire'
  let message = String(item?.msg || 'Valeur invalide.')
  message = message.replace(/^Value error,\s*/i, '')

  if (!/^Value error/i.test(String(item?.msg || ''))) {
    if (item?.type === 'missing') message = 'champ obligatoire'
    else if (/^String should have at least/i.test(message)) message = 'texte trop court'
    else if (/^String should have at most/i.test(message)) message = 'texte trop long'
    else if (/^Input should be greater than or equal to/i.test(message))
      message = 'valeur négative non autorisée'
    else if (/^Input should be greater than/i.test(message)) message = 'valeur trop faible'
    else if (/^Input should be a valid (decimal|number|integer)/i.test(message))
      message = 'nombre invalide'
    else if (/^Input should be/i.test(message)) message = 'valeur invalide'
    else if (/^Field required/i.test(message)) message = 'champ obligatoire'
  }

  return rawField ? `${label} : ${message}` : message
}

function extractErrorMessage(payload, status) {
  const detail = payload?.detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const parts = detail.slice(0, 3).map(friendlyValidationMessage)
    const extra = detail.length > 3 ? ` (+${detail.length - 3} autre(s))` : ''
    return `${parts.join(' · ')}${extra}`
  }
  if (STATUS_FALLBACKS[status]) return STATUS_FALLBACKS[status]
  if (status >= 500) return 'Le serveur a rencontré une erreur. Réessayez dans un instant.'
  return 'Une erreur inattendue est survenue.'
}

export async function apiFetch(path, { method = 'GET', body, token = authToken, signal } = {}) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal,
    })
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new ApiError(
      'Impossible de contacter le serveur. Vérifiez votre connexion puis réessayez.',
      0,
    )
  }

  if (response.status === 204) return null

  let payload = null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      payload = await response.json()
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    throw new ApiError(extractErrorMessage(payload, response.status), response.status, payload)
  }
  return payload
}

/** Lightweight health probe used on app start to detect a cold-starting backend. */
export function checkHealth(signal) {
  return apiFetch('/health', { token: null, signal })
}
