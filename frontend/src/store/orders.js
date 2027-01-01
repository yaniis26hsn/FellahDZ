import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { priceOf, totalOf } from './cart'

// DÉMO : commandes gardées dans le navigateur, à remplacer par l'API.
export const STATUS = {
  en_attente: { label: 'En attente', next: ['acceptee', 'refusee'] },
  acceptee: { label: 'Acceptée', next: ['en_preparation'] },
  en_preparation: { label: 'En préparation', next: ['prete'] },
  prete: { label: 'Prête', next: ['livree'] },
  livree: { label: 'Livrée', next: [] },
  refusee: { label: 'Refusée', next: [] },
}

export const useOrderStore = create(
  persist(
    (set) => ({
      subOrders: [],
      checkout(items, clientId) {
        const reference = `CMD-${Date.now().toString(36).toUpperCase()}`
        const groups = Object.groupBy(items, (item) => item.product.producer_id)
        const created = Object.entries(groups).map(([producerId, lines]) => ({
          id: `${reference}-${producerId}`,
          reference,
          clientId,
          producerId: Number(producerId),
          producer: lines[0].product.farm_name || lines[0].product.producer_name,
          status: 'en_attente',
          total: totalOf(lines),
          lines: lines.map(({ product, quantity }) => ({
            id: product.id,
            name: product.name,
            unitType: product.unit_type,
            price: priceOf(product),
            quantity,
          })),
        }))
        set(({ subOrders }) => ({ subOrders: [...created, ...subOrders] }))
        return reference
      },
      move(id, status) {
        set(({ subOrders }) => ({
          subOrders: subOrders.map((order) =>
            order.id === id && STATUS[order.status].next.includes(status)
              ? { ...order, status }
              : order,
          ),
        }))
      },
    }),
    { name: 'panierlocal-demo-orders' },
  ),
)
