import type { Context, Phase, BtcTrend, LocalRegime } from '@/types/market'

type BadgeValue = Context | Phase | BtcTrend | LocalRegime | string

const colorMap: Record<string, string> = {
  BULL:               'bg-bull/20 text-bull',
  BULL_SQUEEZE:       'bg-bull/20 text-bull',
  BEAR:               'bg-bear/20 text-bear',
  BEAR_SQUEEZE:       'bg-bear/20 text-bear',
  NEUTRAL:            'bg-muted/20 text-muted',
  TRENDING:           'bg-teal/20 text-teal',
  RANGE:              'bg-caution/20 text-caution',
  ACCUMULATION_HINT:  'bg-caution/20 text-caution',
  DISTRIBUTION_HINT:  'bg-caution/20 text-caution',
  UP:                 'bg-bull/20 text-bull',
  DOWN:               'bg-bear/20 text-bear',
  'RISK-ON':          'bg-bull/20 text-bull',
  'RISK-OFF':         'bg-bear/20 text-bear',
}

interface BadgeProps {
  value: BadgeValue
  label?: string
}

export function Badge({ value, label }: BadgeProps) {
  const cls = colorMap[value] ?? 'bg-muted/20 text-muted'
  return (
    <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${cls}`}>
      {label ?? value}
    </span>
  )
}
