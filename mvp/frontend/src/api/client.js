const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function extractDetail(payload) {
  if (!payload || payload.detail === undefined) return null
  if (typeof payload.detail === 'string') return payload.detail
  if (Array.isArray(payload.detail)) {
    return payload.detail
      .map((entry) => {
        const field = Array.isArray(entry.loc) ? entry.loc.slice(1).join('.') : ''
        return field ? `${field} : ${entry.msg}` : entry.msg
      })
      .join(' — ')
  }
  return null
}

export async function apiFetch(path, { method = 'GET', body, token, signal } = {}) {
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
    if (error.name === 'AbortError') throw error
    throw new ApiError(
      'Impossible de contacter le serveur. Vérifiez votre connexion puis réessayez.',
      0
    )
  }

  if (response.status === 204) return null

  let payload
  try {
    payload = await response.json()
  } catch {
    payload = undefined
  }

  if (!response.ok) {
    throw new ApiError(extractDetail(payload) || `Erreur ${response.status}`, response.status)
  }
  return payload
}

export { API_URL }
