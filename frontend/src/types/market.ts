export type Timeframe = '1m' | '5m' | '15m' | '30m' | '1h' | '4h' | '1d'
export type Context   = 'BULL' | 'BEAR' | 'BULL_SQUEEZE' | 'BEAR_SQUEEZE' | 'NEUTRAL'
export type Phase     = 'TRENDING' | 'RANGE' | 'ACCUMULATION_HINT' | 'DISTRIBUTION_HINT'
export type Zone      = 'NearLow' | 'NearMid' | 'NearHigh'
export type Playbook  = 'FADE_LOW' | 'FADE_HIGH'
export type BtcTrend  = 'UP' | 'DOWN' | 'NEUTRAL'
export type LocalRegime = 'RISK-ON' | 'RISK-OFF'
export type Regime    = 'BULL' | 'BEAR' | 'CHOP' | 'UNKNOWN'

export interface Ticker {
  price: number
  change_24h: number
}

export interface OIData {
  oi_usdt: number
}

export interface LSRData {
  long_pct: number
  short_pct: number
  ratio: number
}

export interface FundingData {
  rate: number
}

export interface LiquidationData {
  symbol: string
  long_24h: number
  short_24h: number
  total_24h: number
  exchanges: Record<string, number>
}

export interface AssetSnapshot {
  symbol: string
  price: number | null
  change_24h: number | null
  score: number
  context: Context
  phase: Phase
  quality: number
  playbook: Playbook | null
  zone: Zone | null
  btc_trend: BtcTrend
  local_regime: LocalRegime
  force_vs_btc: number | null
  oi_delta: number | null
  lsr_delta: number | null
  bb_width: number | null
  vol_ratio: number | null
  rsi_tf: Partial<Record<Timeframe, number | null>>
  oi: OIData | null
  lsr: LSRData | null
  funding: FundingData | null
  liquidations: LiquidationData | null
}

export interface RegimeData {
  regime: Regime
  confidence: number
}

export interface SentimentData {
  value: number
  classification: string
  source: string
}

export interface DominanceData {
  btc_pct: number
  eth_pct: number
  top_sectors?: Array<{
    id: string
    name: string
    change_24h: number
    market_cap: number
  }>
}

export interface VolumeAnomaly {
  symbol: string
  ratio: number
  price: number | null
  change_24h: number | null
}

export interface MarketOverview {
  regime: { btc: RegimeData; eth: RegimeData } | null
  sentiment: SentimentData | null
  dominance: DominanceData | null
  btc: {
    price: number | null
    change_24h: number | null
    trend: BtcTrend | null
    local_regime: LocalRegime | null
    score: number | null
    context: Context | null
    liquidations: LiquidationData | null
  }
  eth: {
    price: number | null
    change_24h: number | null
    score: number | null
    context: Context | null
    liquidations: LiquidationData | null
  }
  volume_anomalies: VolumeAnomaly[]
}

// WebSocket message shapes
export type WsMessage =
  | { type: 'tickers';       data: Record<string, Ticker>;        ts: number }
  | { type: 'scores';        data: Record<string, AssetSnapshot>; ts: number }
  | { type: 'full_snapshot'; data: string;                        ts: number }
