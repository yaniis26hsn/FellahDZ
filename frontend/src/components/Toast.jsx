import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useCartStore } from '../store/cart'

export default function Toast() {
  const notice = useCartStore((state) => state.notice)

  useEffect(() => {
    if (!notice) return undefined
    const timer = setTimeout(() => useCartStore.setState({ notice: null }), 2500)
    return () => clearTimeout(timer)
  }, [notice])

  return (
    <div role="status" className="fixed inset-x-0 bottom-4 z-50 flex justify-center px-4">
      {notice && (
        <p className="toast rounded-xl bg-emerald-700 px-4 py-3 text-sm text-white shadow-lg">
          {notice.error || (
            <>
              {notice.name} ajouté au panier ·{' '}
              <Link to="/panier" className="font-semibold underline">
                Voir
              </Link>
            </>
          )}
        </p>
      )}
    </div>
  )
}
