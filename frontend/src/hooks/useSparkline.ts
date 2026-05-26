import { useQuery } from '@tanstack/react-query'
import { api } from '@/api/client'
import type { Timeframe } from '@/types/market'

export function useSparkline(symbol: string, tf: Timeframe = '1h', n = 50) {
  return useQuery({
    queryKey: ['sparkline', symbol, tf],
    queryFn:  () => api.sparkline(symbol, tf, n),
    staleTime: 60_000,
    enabled: !!symbol,
  })
}
