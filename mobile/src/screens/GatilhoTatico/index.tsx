import React, { useState } from 'react'
import {
  View, Text, FlatList, TouchableOpacity,
  ActivityIndicator, RefreshControl, StyleSheet,
} from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { ConnectionDot } from '@/components/ConnectionDot'
import { AssetCard } from './AssetCard'
import { TfSelector } from './TfSelector'
import { useGatilhoLong, useGatilhoShort, useGatilhoLateral, usePrefetchAllTfs } from '@/hooks/useMarketData'
import type { AssetSnapshot, Timeframe } from '@/types/market'

type Tab = 'long' | 'short' | 'lateral'

const TABS: { key: Tab; label: string; color: string }[] = [
  { key: 'long',    label: 'LONG',    color: '#22d07a' },
  { key: 'short',   label: 'SHORT',   color: '#f04b4b' },
  { key: 'lateral', label: 'LATERAL', color: '#a78bfa' },
]

function EmptyList({ loading }: { loading: boolean }) {
  if (loading) {
    return (
      <View style={s.center}>
        <ActivityIndicator color="#2dd4bf" />
      </View>
    )
  }
  return (
    <View style={s.center}>
      <Text style={s.emptyText}>Nenhum ativo encontrado</Text>
    </View>
  )
}

export function GatilhoTaticoScreen() {
  const [tab, setTab] = useState<Tab>('long')
  const [tf, setTf]   = useState<Timeframe>('1h')

  usePrefetchAllTfs('gatilho')

  const longQ    = useGatilhoLong(tf)
  const shortQ   = useGatilhoShort(tf)
  const lateralQ = useGatilhoLateral(tf)

  const queries = { long: longQ, short: shortQ, lateral: lateralQ }
  const { data, isLoading, refetch, isFetching } = queries[tab]
  const assets: AssetSnapshot[] = data ?? []

  return (
    <SafeAreaView style={s.root} edges={['top']}>
      {/* Header */}
      <View style={s.header}>
        <Text style={s.headerTitle}>Gatilho Tático</Text>
        <ConnectionDot />
      </View>

      {/* Timeframe selector */}
      <TfSelector selected={tf} onChange={setTf} />

      {/* Tab bar */}
      <View style={s.tabBar}>
        {TABS.map(({ key, label, color }) => {
          const active = tab === key
          return (
            <TouchableOpacity
              key={key}
              style={[s.tab, active && { borderBottomColor: color, borderBottomWidth: 2 }]}
              onPress={() => setTab(key)}
            >
              <Text style={[s.tabText, { color: active ? color : '#475569' }]}>
                {label}
              </Text>
            </TouchableOpacity>
          )
        })}
      </View>

      {/* Lista de ativos */}
      <FlatList
        data={assets}
        keyExtractor={(item) => item.symbol}
        renderItem={({ item }) => <AssetCard asset={item} tf={tf} />}
        contentContainerStyle={assets.length === 0 ? s.flatListEmpty : { paddingBottom: 20, paddingTop: 6 }}
        ListEmptyComponent={<EmptyList loading={isLoading} />}
        refreshControl={
          <RefreshControl
            refreshing={isFetching && !isLoading}
            onRefresh={refetch}
            tintColor="#2dd4bf"
          />
        }
      />
    </SafeAreaView>
  )
}

const s = StyleSheet.create({
  root:       { flex: 1, backgroundColor: '#0b0b0f' },
  header:     { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingHorizontal: 16, paddingVertical: 12 },
  headerTitle:{ color: '#e2e8f0', fontSize: 18, fontWeight: '700' },
  tabBar:     { flexDirection: 'row', borderBottomWidth: 1, borderBottomColor: '#1e1e28' },
  tab:        { flex: 1, alignItems: 'center', paddingVertical: 10 },
  tabText:    { fontSize: 12, fontWeight: '600', letterSpacing: 0.5 },
  center:     { flex: 1, alignItems: 'center', justifyContent: 'center', paddingTop: 80 },
  emptyText:  { color: '#475569', fontSize: 14 },
  flatListEmpty: { flex: 1 },
})
