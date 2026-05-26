import React from 'react'
import { ScrollView, TouchableOpacity, Text, View } from 'react-native'
import type { Timeframe } from '@/types/market'

const TIMEFRAMES: Timeframe[] = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']

interface TfSelectorProps {
  selected: Timeframe
  onChange: (tf: Timeframe) => void
}

export function TfSelector({ selected, onChange }: TfSelectorProps) {
  return (
    <View style={{ backgroundColor: '#111116', paddingVertical: 8, paddingHorizontal: 12 }}>
      <ScrollView horizontal showsHorizontalScrollIndicator={false}>
        <View style={{ flexDirection: 'row', gap: 6 }}>
          {TIMEFRAMES.map((tf) => {
            const active = tf === selected
            return (
              <TouchableOpacity
                key={tf}
                onPress={() => onChange(tf)}
                style={{
                  paddingHorizontal: 14,
                  paddingVertical: 6,
                  borderRadius: 6,
                  backgroundColor: active ? '#2dd4bf' : '#17171e',
                  borderWidth: 1,
                  borderColor: active ? '#2dd4bf' : '#1e1e28',
                }}
              >
                <Text
                  style={{
                    color: active ? '#0b0b0f' : '#94a3b8',
                    fontSize: 12,
                    fontWeight: active ? '700' : '400',
                  }}
                >
                  {tf}
                </Text>
              </TouchableOpacity>
            )
          })}
        </View>
      </ScrollView>
    </View>
  )
}
