import { useQuery, useQueryClient, keepPreviousData } from '@tanstack/react-query'
import { useEffect } from 'react'
import { api } from '@/api/client'
import type { Timeframe } from '@/types/market'

const ALL_TFS: Timeframe[] = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']

export function useOverview() {
  return useQuery({
    queryKey: ['overview'],
    queryFn: api.overview,
    refetchInterval: 60_000,
  })
}

export function useAssets(tf: Timeframe = '1h') {
  return useQuery({
    queryKey: ['assets', tf],
    queryFn: () => api.assets(tf),
    refetchInterval: 60_000,
    placeholderData: keepPreviousData,
  })
}

export function useGatilhoLong(tf: Timeframe = '1h') {
  return useQuery({
    queryKey: ['gatilho', 'long', tf],
    queryFn: () => api.gatilhoLong(tf),
    refetchInterval: 60_000,
    placeholderData: keepPreviousData,
  })
}

export function useGatilhoShort(tf: Timeframe = '1h') {
  return useQuery({
    queryKey: ['gatilho', 'short', tf],
    queryFn: () => api.gatilhoShort(tf),
    refetchInterval: 60_000,
    placeholderData: keepPreviousData,
  })
}

export function useGatilhoLateral(tf: Timeframe = '1h') {
  return useQuery({
    queryKey: ['gatilho', 'lateral', tf],
    queryFn: () => api.gatilhoLateral(tf),
    refetchInterval: 60_000,
    placeholderData: keepPreviousData,
  })
}

export function useForcaRelativa(tf: Timeframe = '1h') {
  return useQuery({
    queryKey: ['forca-relativa', tf],
    queryFn: () => api.forcaRelativa(tf),
    refetchInterval: 60_000,
    placeholderData: keepPreviousData,
  })
}

/** Pré-carrega todos os timeframes em background ao montar uma página. */
export function usePrefetchAllTfs(type: 'assets' | 'gatilho' | 'forca-relativa') {
  const qc = useQueryClient()
  useEffect(() => {
    for (const tf of ALL_TFS) {
      if (type === 'assets') {
        qc.prefetchQuery({ queryKey: ['assets', tf], queryFn: () => api.assets(tf), staleTime: 30_000 })
      } else if (type === 'gatilho') {
        qc.prefetchQuery({ queryKey: ['gatilho', 'long', tf],    queryFn: () => api.gatilhoLong(tf),    staleTime: 30_000 })
        qc.prefetchQuery({ queryKey: ['gatilho', 'short', tf],   queryFn: () => api.gatilhoShort(tf),   staleTime: 30_000 })
        qc.prefetchQuery({ queryKey: ['gatilho', 'lateral', tf], queryFn: () => api.gatilhoLateral(tf), staleTime: 30_000 })
      } else {
        qc.prefetchQuery({ queryKey: ['forca-relativa', tf], queryFn: () => api.forcaRelativa(tf), staleTime: 30_000 })
      }
    }
  }, [qc, type])
}
