import { STATUS } from '../store/orders'

const STEPS = ['en_attente', 'acceptee', 'en_preparation', 'prete', 'livree']

export default function OrderTimeline({ status }) {
  if (status === 'refusee') {
    return <p className="mt-3 text-sm font-semibold text-red-700">Commande refusée</p>
  }
  const current = STEPS.indexOf(status)

  return (
    <ol className="mt-3 grid grid-cols-5 gap-1 text-center text-[11px] leading-tight">
      {STEPS.map((step, index) => (
        <li key={step} aria-current={index === current ? 'step' : undefined}>
          <span
            className={`block h-1.5 rounded-full ${index <= current ? 'bg-emerald-600' : 'bg-stone-200'}`}
          />
          <span
            className={`mt-1 block ${index === current ? 'font-semibold text-emerald-700' : 'text-stone-500'}`}
          >
            {STATUS[step].label}
          </span>
        </li>
      ))}
    </ol>
  )
}
