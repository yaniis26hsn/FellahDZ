import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <section className="mx-auto max-w-xl px-4 py-20 text-center">
      <p className="text-6xl" aria-hidden="true">
        🧺
      </p>
      <p className="mt-4 text-sm font-semibold uppercase tracking-wide text-emerald-700">
        Erreur 404
      </p>
      <h1 className="mt-1 text-2xl font-bold text-stone-900">Cette page n&apos;existe pas</h1>
      <p className="mt-2 text-stone-600">
        Le panier est vide par ici… Revenez au catalogue pour découvrir les produits des
        producteurs.
      </p>
      <Link
        to="/"
        className="mt-6 inline-flex rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-700"
      >
        Retour au catalogue
      </Link>
    </section>
  )
}
