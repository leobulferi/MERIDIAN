import type { HTMLAttributes } from 'react'

type Variant = 'neutral' | 'accent' | 'warning' | 'danger' | 'success'

const VARIANT_CLASSES: Record<Variant, string> = {
  neutral: 'bg-surface-hover text-text-muted border-border',
  accent: 'bg-accent/15 text-accent-soft border-accent/30',
  warning: 'bg-warning/15 text-warning border-warning/30',
  danger: 'bg-danger/15 text-danger border-danger/30',
  success: 'bg-success/15 text-success border-success/30',
}

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: Variant
}

export function Badge({ variant = 'neutral', className = '', children, ...rest }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${VARIANT_CLASSES[variant]} ${className}`}
      {...rest}
    >
      {children}
    </span>
  )
}
