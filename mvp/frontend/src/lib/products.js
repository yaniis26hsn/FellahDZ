const PRODUCT_EMOJIS = [
  ['tomate', '🍅'],
  ['courgette', '🥒'],
  ['carotte', '🥕'],
  ['fraise', '🍓'],
  ['orange', '🍊'],
  ['citron', '🍋'],
  ['poivron', '🫑'],
  ['menthe', '🌿'],
  ['coriandre', '🌿'],
  ['oignon', '🧅'],
  ['miel', '🍯'],
  ['pomme de terre', '🥔'],
  ['pomme', '🍎'],
  ['aubergine', '🍆'],
  ['concombre', '🥒'],
  ['salade', '🥬'],
  ['laitue', '🥬'],
  ['epinard', '🥬'],
  ['raisin', '🍇'],
  ['cerise', '🍒'],
  ['pasteque', '🍉'],
  ['melon', '🍈'],
  ['datte', '🌴'],
  ['figue', '🫐'],
  ['peche', '🍑'],
  ['abricot', '🍑'],
  ['grenade', '🍎'],
  ['ail', '🧄'],
  ['navet', '🥬'],
  ['chou', '🥬'],
  ['haricot', '🫛'],
  ['petit pois', '🫛'],
  ['artichaut', '🌿'],
  ['betterave', '🍠'],
]

const CATEGORY_EMOJIS = {
  fruits: '🍎',
  legumes: '🥕',
  autres: '🧺',
}

export const CATEGORY_LABELS = {
  fruits: 'Fruits',
  legumes: 'Légumes',
  autres: 'Autres',
}

export function productEmoji(name, category) {
  const normalized = (name || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
  const match = PRODUCT_EMOJIS.find(([key]) => normalized.includes(key))
  if (match) return match[1]
  return CATEGORY_EMOJIS[category] || '🧺'
}
