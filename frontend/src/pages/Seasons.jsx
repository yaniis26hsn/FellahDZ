import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import Alert from '../components/Alert'
import Spinner from '../components/Spinner'
import { MONTHS } from '../lib/seasons'

export default function Seasons() {
  const [month, setMonth] = useState(new Date().getMonth() + 1)
  const [entries, setEntries] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    apiFetch('/api/seasonality', { token: null })
      .then((data) => setEntries(data.items))
      .catch((err) => setError(err.message))
  }, [])

  const inSeason = entries?.filter((entry) => entry.months.includes(month))

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-bold text-stone-900">Quoi manger en {MONTHS[month - 1]} ?</h1>
      <div className="mt-4 flex flex-wrap gap-2">
        {MONTHS.map((name, index) => (
          <button
            key={name}
            type="button"
            onClick={() => setMonth(index + 1)}
            aria-pressed={month === index + 1}
            className={`rounded-full border px-3 py-1 text-sm ${month === index + 1 ? 'border-emerald-600 bg-emerald-600 text-white' : 'border-stone-300'}`}
          >
            {name}
          </button>
        ))}
      </div>
      {error && (
        <Alert type="error" className="mt-5">
          {error}
        </Alert>
      )}
      {!entries && !error && (
        <div className="mt-6">
          <Spinner />
        </div>
      )}
      {inSeason?.length === 0 && (
        <p className="mt-6 text-stone-600">Aucun produit répertorié ce mois-ci.</p>
      )}
      <ul className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3">
        {inSeason?.map((entry) => (
          <li
            key={entry.normalized_name}
            className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 font-medium text-emerald-800"
          >
            {entry.display_name}
          </li>
        ))}
      </ul>
    </div>
  )
}
