import type { RiskLevel } from '../types/api'

export const tierStyles: Record<RiskLevel, { label: string; className: string }> = {
  critical: {
    label: 'Critical',
    className: 'bg-rose-100 text-rose-800 border-rose-200 dark:bg-rose-950 dark:text-rose-200 dark:border-rose-900',
  },
  high: {
    label: 'High',
    className: 'bg-orange-100 text-orange-800 border-orange-200 dark:bg-orange-950 dark:text-orange-200 dark:border-orange-900',
  },
  medium: {
    label: 'Medium',
    className: 'bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-950 dark:text-amber-200 dark:border-amber-900',
  },
  low: {
    label: 'Low',
    className: 'bg-emerald-100 text-emerald-800 border-emerald-200 dark:bg-emerald-950 dark:text-emerald-200 dark:border-emerald-900',
  },
}

export function getTier(level?: string | null) {
  const key = (level || 'low').toLowerCase() as RiskLevel
  return tierStyles[key] || tierStyles.low
}
