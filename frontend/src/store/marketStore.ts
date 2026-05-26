import { create } from 'zustand'
import type { AssetSnapshot, Ticker } from '@/types/market'

export type ConnectionStatus = 'connecting' | 'connected' | 'disconnected'

interface MarketState {
  // WebSocket
  status: ConnectionStatus
  setStatus: (s: ConnectionStatus) => void

  // Live tickers — atualizados a cada ~2s pelo WS
  tickers: Record<string, Ticker>
  setTickers: (t: Record<string, Ticker>) => void

  // Snapshots com score/indicadores — atualizados a cada ~30s pelo WS
  snapshots: Record<string, AssetSnapshot>
  setSnapshots: (s: Record<string, AssetSnapshot>) => void

  // Helpers
  snapshot: (symbol: string) => AssetSnapshot | undefined
  price: (symbol: string) => number | undefined
  activeSymbols: () => string[]
}

export const useMarketStore = create<MarketState>((set, get) => ({
  status: 'connecting',
  setStatus: (status) => set({ status }),

  tickers: {},
  setTickers: (tickers) => set({ tickers }),

  snapshots: {},
  setSnapshots: (snapshots) => set({ snapshots }),

  snapshot: (symbol) => get().snapshots[symbol],
  price: (symbol) => get().tickers[symbol]?.price,
  activeSymbols: () => Object.keys(get().tickers),
}))
