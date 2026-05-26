import type { AssetSnapshot, Timeframe } from '@/types/market'

export interface AssetFilters {
  oiDir:    'all' | 'rising' | 'falling'
  lsrDir:   'all' | 'falling' | 'rising'
  funding:  'all' | 'negative' | 'positive'
  rsiRange: 'all' | 'lt40' | 'gt60'
  btcForce: 'all' | 'stronger' | 'weaker'
}

export function defaultFilters(): AssetFilters {
  return { oiDir: 'all', lsrDir: 'all', funding: 'all', rsiRange: 'all', btcForce: 'all' }
}

export function hasActiveFilters(f: AssetFilters): boolean {
  return (
    f.oiDir !== 'all' || f.lsrDir !== 'all' || f.funding !== 'all' ||
    f.rsiRange !== 'all' || f.btcForce !== 'all'
  )
}

export function applyFilters(
  items: AssetSnapshot[],
  f: AssetFilters,
  tf: Timeframe,
): AssetSnapshot[] {
  if (!hasActiveFilters(f)) return items
  return items.filter((a) => {
    if (f.oiDir !== 'all') {
      if (a.oi_delta == null) return false
      if (f.oiDir === 'rising'  && a.oi_delta <= 0) return false
      if (f.oiDir === 'falling' && a.oi_delta >= 0) return false
    }
    if (f.lsrDir !== 'all') {
      if (a.lsr_delta == null) return false
      if (f.lsrDir === 'rising'  && a.lsr_delta <= 0) return false
      if (f.lsrDir === 'falling' && a.lsr_delta >= 0) return false
    }
    if (f.funding !== 'all') {
      if (a.funding?.rate == null) return false
      if (f.funding === 'negative' && a.funding.rate >= 0) return false
      if (f.funding === 'positive' && a.funding.rate <= 0) return false
    }
    if (f.rsiRange !== 'all') {
      const rsi = a.rsi_tf[tf]
      if (rsi == null) return false
      if (f.rsiRange === 'lt40' && rsi >= 40) return false
      if (f.rsiRange === 'gt60' && rsi <= 60) return false
    }
    if (f.btcForce !== 'all') {
      if (a.force_vs_btc == null) return false
      if (f.btcForce === 'stronger' && a.force_vs_btc <= 0) return false
      if (f.btcForce === 'weaker'   && a.force_vs_btc >= 0) return false
    }
    return true
  })
}
