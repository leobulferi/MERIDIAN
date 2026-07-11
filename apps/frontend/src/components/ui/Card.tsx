import type { HTMLAttributes } from 'react'

export function Card({ className = '', children, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={`rounded-card border border-border bg-surface p-5 ${className}`} {...rest}>
      {children}
    </div>
  )
}
