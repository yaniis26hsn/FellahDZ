export default function Spinner({ label = 'Chargement…', size = 'md' }) {
  const dimensions = size === 'sm' ? 'h-4 w-4 border-2' : 'h-8 w-8 border-[3px]'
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
    </span>
  )
}
