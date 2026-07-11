interface LogoProps {
  showWordmark?: boolean
  className?: string
}

/** Original mark: a circle bisected by a vertical line — a meridian line on a globe. */
export function Logo({ showWordmark = true, className = '' }: LogoProps) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <svg viewBox="0 0 100 100" width="24" height="24" role="img" aria-label="Meridian">
        <circle cx="50" cy="50" r="34" fill="none" stroke="currentColor" strokeWidth="9" />
        <line
          x1="50"
          y1="13"
          x2="50"
          y2="87"
          stroke="currentColor"
          strokeWidth="9"
          strokeLinecap="round"
        />
      </svg>
      {showWordmark && (
        <span className="text-base font-semibold tracking-tight text-text">Meridian</span>
      )}
    </span>
  )
}
