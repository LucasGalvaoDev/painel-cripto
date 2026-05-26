import React, { memo } from 'react'
import { View, Text } from 'react-native'
import { Badge } from '@/components/Badge'
import { ScoreBar } from '@/components/ScoreBar'
import { useMarketStore } from '@/store/marketStore'
import type { AssetSnapshot, Timeframe } from '@/types/market'

interface AssetCardProps {
  asset: AssetSnapshot
  tf: Timeframe
}

function formatPrice(p: number | null): string {
  if (p == null) return '—'
  if (p >= 1000) return `$${(p / 1000).toFixed(2)}k`
  if (p >= 1)    return `$${p.toFixed(2)}`
  return `$${p.toFixed(4)}`
}

function formatChange(c: number | null): string {
  if (c == null) return '—'
  return `${c >= 0 ? '+' : ''}${c.toFixed(2)}%`
}

function AssetCardComponent({ asset, tf }: AssetCardProps) {
  const livePrice = useMarketStore((s) => s.price(asset.symbol))
  const price     = livePrice ?? asset.price
  const change    = asset.change_24h
  const rsi       = asset.rsi_tf[tf]

  const changeColor = (change ?? 0) >= 0 ? '#22d07a' : '#f04b4b'
  const ticker      = asset.symbol.replace('USDT', '')

  return (
    <View
      style={{
        backgroundColor: '#111116',
        borderRadius: 10,
        padding: 12,
        marginHorizontal: 12,
        marginVertical: 5,
        borderWidth: 1,
        borderColor: '#1e1e28',
      }}
    >
      {/* Header: símbolo + preço */}
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <Text style={{ color: '#e2e8f0', fontSize: 15, fontWeight: '700' }}>{ticker}</Text>
        <View style={{ alignItems: 'flex-end' }}>
          <Text style={{ color: '#e2e8f0', fontSize: 14, fontWeight: '600' }}>
            {formatPrice(price)}
          </Text>
          <Text style={{ color: changeColor, fontSize: 11 }}>
            {formatChange(change)}
          </Text>
        </View>
      </View>

      {/* Score bar */}
      <ScoreBar score={asset.score} />

      {/* Info row: RSI + badges */}
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
        {rsi != null && (
          <Text style={{ color: '#94a3b8', fontSize: 11 }}>
            RSI {tf}: <Text style={{ color: '#e2e8f0', fontWeight: '600' }}>{rsi.toFixed(0)}</Text>
          </Text>
        )}
        <Badge value={asset.context} />
        <Badge value={asset.phase} />
        {asset.playbook && (
          <View style={{ backgroundColor: '#f59e0b22', borderRadius: 4, paddingHorizontal: 6, paddingVertical: 2 }}>
            <Text style={{ color: '#f59e0b', fontSize: 10, fontWeight: '600' }}>
              {asset.playbook}
            </Text>
          </View>
        )}
      </View>

      {/* Funding + OI delta */}
      {(asset.funding || asset.oi_delta != null) && (
        <View style={{ flexDirection: 'row', gap: 12, marginTop: 6 }}>
          {asset.funding && (
            <Text style={{ color: '#475569', fontSize: 10 }}>
              FR: <Text style={{ color: (asset.funding.rate ?? 0) >= 0 ? '#22d07a' : '#f04b4b' }}>
                {((asset.funding.rate ?? 0) * 100).toFixed(4)}%
              </Text>
            </Text>
          )}
          {asset.oi_delta != null && (
            <Text style={{ color: '#475569', fontSize: 10 }}>
              OI: <Text style={{ color: asset.oi_delta >= 0 ? '#22d07a' : '#f04b4b' }}>
                {asset.oi_delta >= 0 ? '+' : ''}{asset.oi_delta.toFixed(1)}%
              </Text>
            </Text>
          )}
        </View>
      )}
    </View>
  )
}

export const AssetCard = memo(AssetCardComponent)
