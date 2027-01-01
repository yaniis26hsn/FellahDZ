/** French display helpers. API decimals arrive as strings and are formatted here only. */

const priceFormatter = new Intl.NumberFormat('fr-FR', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const quantityFormatter = new Intl.NumberFormat('fr-FR', {
  minimumFractionDigits: 0,
  maximumFractionDigits: 3,
})

export const CATEGORY_LABELS = {
  fruits: 'Fruits',
  legumes: 'Légumes',
  autres: 'Autres',
}

export const CATEGORY_OPTIONS = [
  { value: 'fruits', label: 'Fruits' },
  { value: 'legumes', label: 'Légumes' },
  { value: 'autres', label: 'Autres' },
]

export const UNIT_LABELS = {
  unite: 'unité',
  poids: 'kg',
}

export const ROLE_LABELS = {
  client: 'Client',
  producteur: 'Producteur',
}

/** "1200.00" -> "1 200,00 DA" */
export function formatPrice(value) {
  const number = Number(value)
  if (!Number.isFinite(number)) return '—'
  return `${priceFormatter.format(number)} DA`
}

/** "1.500" + "poids" -> "1,5 kg"; "24.000" + "unite" -> "24 unités" */
export function formatQuantity(value, unitType) {
  const number = Number(value)
  if (!Number.isFinite(number)) return '—'
  if (unitType === 'unite') {
    const rounded = Math.round(number)
    return `${rounded} ${Math.abs(rounded) >= 2 ? 'unités' : 'unité'}`
  }
  return `${quantityFormatter.format(number)} kg`
}

/** "1200.00" + "unite" -> "1 200,00 DA / unité" */
export function formatUnitPrice(value, unitType) {
  const unit = UNIT_LABELS[unitType] || ''
  const price = formatPrice(value)
  return unit ? `${price} / ${unit}` : price
}

/** Format an ISO date/datetime as DD/MM/YYYY without timezone drift. */
export function formatDate(value) {
  if (!value) return '—'
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(value))
  if (!match) return String(value)
  return `${match[3]}/${match[2]}/${match[1]}`
}
