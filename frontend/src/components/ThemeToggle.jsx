import { useState } from 'react'
import Icon from './Icon'

export default function ThemeToggle() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))

  function toggle() {
    document.documentElement.classList.toggle('dark', !dark)
    localStorage.setItem('theme', dark ? 'light' : 'dark')
    setDark(!dark)
  }

  return (
    <button
      type="button"
      onClick={toggle}
      className="rounded-lg px-3 py-2 text-sm hover:bg-stone-100"
      aria-label={dark ? 'Passer en mode clair' : 'Passer en mode sombre'}
    >
      <Icon name={dark ? 'soleil' : 'lune'} className="h-5 w-5" />
    </button>
  )
}
