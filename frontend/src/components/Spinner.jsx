import { useEffect, useState } from 'react'

export default function Spinner({ label = 'Chargement…', size = 'md' }) {
  const dimensions = size === 'sm' ? 'h-4 w-4 border-2' : 'h-8 w-8 border-[3px]'
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 5000)
    return () => clearTimeout(timer)
  }, [])

  return (
    <span
      className="inline-flex items-center gap-2.5 text-sm text-stone-600"
      role="status"
      aria-live="polite"
    >
      <span
        className={`${dimensions} inline-block shrink-0 animate-spin rounded-full border-emerald-600 border-t-transparent`}
        aria-hidden="true"
      />
      {label ? <span>{label}</span> : <span className="sr-only">Chargement…</span>}
      {slow && size !== 'sm' && <span>Le serveur démarre, patientez…</span>}
    </span>
  )
}
