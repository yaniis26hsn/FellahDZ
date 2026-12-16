export const STATUS_LABELS = {
  en_attente: 'En attente',
  acceptee: 'Acceptée',
  en_preparation: 'En préparation',
  prete: 'Prête',
  livree: 'Livrée',
  refusee: 'Refusée',
  en_cours: 'En cours',
}

export const STATUS_STYLES = {
  en_attente: 'bg-amber-100 text-amber-800',
  acceptee: 'bg-sky-100 text-sky-800',
  en_preparation: 'bg-indigo-100 text-indigo-800',
  prete: 'bg-violet-100 text-violet-800',
  livree: 'bg-emerald-100 text-emerald-800',
  refusee: 'bg-rose-100 text-rose-800',
  en_cours: 'bg-sky-100 text-sky-800',
}

export function formatDA(value) {
  const number = Number(value ?? 0)
  return `${number.toLocaleString('fr-FR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} DA`
}

export function formatQty(value, unitType, { withUnit = true } = {}) {
  const number = Number(value ?? 0)
  const formatted = number.toLocaleString('fr-FR', { maximumFractionDigits: 3 })
  if (!withUnit) return formatted
  if (unitType === 'poids') return `${formatted} kg`
  return `${formatted} ${number > 1 ? 'unités' : 'unité'}`
}

export function unitLabel(unitType) {
  return unitType === 'poids' ? '/ kg' : '/ unité'
}

export function parseServerDate(isoString) {
  if (!isoString) return null
  const hasZone = /[zZ]|[+-]\d{2}:?\d{2}$/.test(isoString)
  return new Date(hasZone ? isoString : `${isoString}Z`)
}

export function formatDate(isoString) {
  const date = parseServerDate(isoString)
  if (!date || Number.isNaN(date.getTime())) return '—'
  return date.toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function toLocalInput(isoString) {
  const date = parseServerDate(isoString)
  if (!date || Number.isNaN(date.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours()
  )}:${pad(date.getMinutes())}`
}

export function fromLocalInput(localValue) {
  if (!localValue) return null
  const date = new Date(localValue)
  if (Number.isNaN(date.getTime())) return null
  return date.toISOString()
}

export function nowLocalInput() {
  return toLocalInput(new Date().toISOString())
}
