import React from 'react'
import { View, Text } from 'react-native'
import { useMarketStore } from '@/store/marketStore'

const DOT_COLORS = {
  connected:    '#22d07a',
  connecting:   '#f59e0b',
  disconnected: '#f04b4b',
}

const LABELS = {
  connected:    'AO VIVO',
  connecting:   'CONECTANDO',
  disconnected: 'OFFLINE',
}

export function ConnectionDot() {
  const status = useMarketStore((s) => s.status)
  const color  = DOT_COLORS[status]

  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 5 }}>
      <View style={{ width: 7, height: 7, borderRadius: 4, backgroundColor: color }} />
      <Text style={{ color, fontSize: 10, fontWeight: '600', letterSpacing: 0.5 }}>
        {LABELS[status]}
      </Text>
    </View>
  )
}
