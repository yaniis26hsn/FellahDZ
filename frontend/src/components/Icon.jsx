const PATHS = {
  legumes: 'M5 19C5 9 11 5 20 4c0 10-5 15-12 15H5Zm0 0 8-8',
  fruits: 'M12 8c-5-3-9 1-8 6s5 8 8 5c3 3 7 0 8-5s-3-9-8-6Zm0 0c0-3 1-4 3-5',
  autres: 'M7 8h10l1 3v9H6v-9l1-3Zm1-4h8v4H8V4Z',
  prix: 'M3 12V4h8l10 10-7 7L3 12Zm5-4h.01',
  panier: 'M4 10h16l-2 10H6L4 10Zm4 0 4-7 4 7',
}

export default function Icon({ name, className = 'h-6 w-6' }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d={PATHS[name] || PATHS.autres} />
    </svg>
  )
}
