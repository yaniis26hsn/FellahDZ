import assert from 'node:assert/strict'
import test from 'node:test'
import { formatPrice, formatQuantity } from '../src/lib/format.js'
import { MONTHS } from '../src/lib/seasons.js'
import { STATUS } from '../src/store/orders.js'

test('le calendrier compte douze mois', () => assert.equal(MONTHS.length, 12))

test('les prix sont affichés en dinars', () => assert.match(formatPrice('650'), /650,00/))

test('un poids est affiché en kg', () => assert.match(formatQuantity('0.5', 'poids'), /0,5.*kg/))

test('une commande en attente peut être acceptée ou refusée', () => {
  assert.deepEqual(STATUS.en_attente.next, ['acceptee', 'refusee'])
})

test('une commande terminée ne change plus', () => {
  assert.deepEqual(STATUS.livree.next, [])
  assert.deepEqual(STATUS.refusee.next, [])
})
