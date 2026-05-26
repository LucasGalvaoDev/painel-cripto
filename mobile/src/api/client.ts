import { QueryClient } from '@tanstack/react-query'
import { API_URL } from '@/config'
import type { AssetSnapshot, MarketOverview, Timeframe } from '@/types/market'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 2,
      refetchOnWindowFocus: false,
    },
  },
})

async function apiFetch<T>(path: string): Promise<T> {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), 10_000)
  try {
    const res = await fetch(`${API_URL}${path}`, { signal: ctrl.signal })
    if (!res.ok) throw new Error(`API ${res.status}: ${path}`)
    return res.json() as Promise<T>
  } finally {
    clearTimeout(timer)
  }
}

export const api = {
  overview:       ()                                    => apiFetch<MarketOverview>('/api/market/overview'),
  assets:         (tf: Timeframe = '1h')               => apiFetch<AssetSnapshot[]>(`/api/assets?tf=${tf}`),
  gatilhoLong:    (tf: Timeframe = '1h')               => apiFetch<AssetSnapshot[]>(`/api/gatilho/long?tf=${tf}`),
  gatilhoShort:   (tf: Timeframe = '1h')               => apiFetch<AssetSnapshot[]>(`/api/gatilho/short?tf=${tf}`),
  gatilhoLateral: (tf: Timeframe = '1h')               => apiFetch<AssetSnapshot[]>(`/api/gatilho/lateral?tf=${tf}`),
  forcaRelativa:  (tf: Timeframe = '1h')               => apiFetch<AssetSnapshot[]>(`/api/forca-relativa?tf=${tf}`),
  sparkline:      (symbol: string, tf: Timeframe = '1h', n = 50) =>
    apiFetch<number[]>(`/api/sparkline/${symbol}?tf=${tf}&n=${n}`),
}
