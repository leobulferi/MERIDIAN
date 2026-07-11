import type { HTMLAttributes } from 'react'

export function Skeleton({ className = '', ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      role="status"
      aria-label="Loading"
      className={`animate-pulse rounded-control bg-surface-hover ${className}`}
      {...rest}
    />
  )
}
