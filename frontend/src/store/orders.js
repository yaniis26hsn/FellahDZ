export const STATUS = {
  en_attente: { label: 'En attente', next: ['acceptee', 'refusee'] },
  acceptee: { label: 'Acceptée', next: ['en_preparation'] },
  en_preparation: { label: 'En préparation', next: ['prete'] },
  prete: { label: 'Prête', next: ['livree'] },
  livree: { label: 'Livrée', next: [] },
  refusee: { label: 'Refusée', next: [] },
}
