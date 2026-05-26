import React from 'react'
import { View, Text } from 'react-native'

interface ScoreBarProps {
  score: number | null | undefined
}

function scoreColor(score: number): string {
  if (score >= 70) return '#22d07a'
  if (score >= 55) return '#2dd4bf'
  if (score >= 45) return '#94a3b8'
  if (score >= 30) return '#f59e0b'
  return '#f04b4b'
}

export function ScoreBar({ score }: ScoreBarProps) {
  const s = score ?? 0
  const color = scoreColor(s)

  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
      <View
        style={{
          flex: 1,
          height: 6,
          backgroundColor: '#1e1e28',
          borderRadius: 3,
          overflow: 'hidden',
        }}
      >
        <View
          style={{
            width: `${s}%`,
            height: '100%',
            backgroundColor: color,
            borderRadius: 3,
          }}
        />
      </View>
      <Text style={{ color, fontSize: 12, width: 28, textAlign: 'right' }}>
        {s.toFixed(0)}
      </Text>
    </View>
  )
}
