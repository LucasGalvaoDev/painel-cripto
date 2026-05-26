import React from 'react'
import { Text, View } from 'react-native'
import type { Context, Phase, BtcTrend, LocalRegime } from '@/types/market'

type BadgeVariant = Context | Phase | BtcTrend | LocalRegime

const STYLES: Record<string, { bg: string; text: string; label: string }> = {
  BULL:               { bg: '#22d07a22', text: '#22d07a', label: 'BULL' },
  BULL_SQUEEZE:       { bg: '#22d07a22', text: '#22d07a', label: 'BULL SQZ' },
  BEAR:               { bg: '#f04b4b22', text: '#f04b4b', label: 'BEAR' },
  BEAR_SQUEEZE:       { bg: '#f04b4b22', text: '#f04b4b', label: 'BEAR SQZ' },
  NEUTRAL:            { bg: '#47556922', text: '#94a3b8', label: 'NEUTRAL' },
  TRENDING:           { bg: '#38bdf822', text: '#38bdf8', label: 'TREND' },
  RANGE:              { bg: '#a78bfa22', text: '#a78bfa', label: 'RANGE' },
  ACCUMULATION_HINT:  { bg: '#22d07a22', text: '#22d07a', label: 'ACCUM' },
  DISTRIBUTION_HINT:  { bg: '#f59e0b22', text: '#f59e0b', label: 'DIST' },
  UP:                 { bg: '#22d07a22', text: '#22d07a', label: '↑ BTC' },
  DOWN:               { bg: '#f04b4b22', text: '#f04b4b', label: '↓ BTC' },
  'RISK-ON':          { bg: '#22d07a22', text: '#22d07a', label: 'RISK-ON' },
  'RISK-OFF':         { bg: '#f04b4b22', text: '#f04b4b', label: 'RISK-OFF' },
}

interface BadgeProps {
  value: BadgeVariant | string
}

export function Badge({ value }: BadgeProps) {
  if (value == null) return null
  const style = STYLES[value] ?? { bg: '#47556922', text: '#94a3b8', label: String(value) }

  return (
    <View
      style={{
        backgroundColor: style.bg,
        borderRadius: 4,
        paddingHorizontal: 6,
        paddingVertical: 2,
      }}
    >
      <Text style={{ color: style.text, fontSize: 10, fontWeight: '600' }}>
        {style.label}
      </Text>
    </View>
  )
}
