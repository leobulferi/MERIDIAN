import type { SVGProps } from 'react'

/**
 * Small hand-drawn nav icons in the app's restrained geometric style (plain strokes,
 * no filled illustrations) — keeps the icon set dependency-free.
 */

function BaseIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    />
  )
}

export function HomeIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <BaseIcon {...props}>
      <path d="M3 9.5 10 3l7 6.5" />
      <path d="M5 8.5V17h10V8.5" />
    </BaseIcon>
  )
}

export function PortfolioIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <BaseIcon {...props}>
      <rect x="3" y="7" width="14" height="9" rx="1.5" />
      <path d="M7 7V5.5A1.5 1.5 0 0 1 8.5 4h3A1.5 1.5 0 0 1 13 5.5V7" />
    </BaseIcon>
  )
}

export function MarketsIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <BaseIcon {...props}>
      <path d="M3 16 8 10l3.5 3L17 5" />
      <path d="M12.5 5H17v4.5" />
    </BaseIcon>
  )
}

export function LearnIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <BaseIcon {...props}>
      <path d="M10 6c-1.2-1-3-1.5-6-1.5v10.5c3 0 4.8.5 6 1.5 1.2-1 3-1.5 6-1.5V4.5c-3 0-4.8.5-6 1.5Z" />
      <path d="M10 6v10.5" />
    </BaseIcon>
  )
}

export function SettingsIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <BaseIcon {...props}>
      <circle cx="10" cy="10" r="2.8" />
      <path d="M10 3.5v2M10 14.5v2M3.5 10h2M14.5 10h2M5.6 5.6l1.4 1.4M13 13l1.4 1.4M14.4 5.6 13 7M7 13l-1.4 1.4" />
    </BaseIcon>
  )
}

export function MenuIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <BaseIcon {...props}>
      <path d="M3 5.5h14M3 10h14M3 14.5h14" />
    </BaseIcon>
  )
}
