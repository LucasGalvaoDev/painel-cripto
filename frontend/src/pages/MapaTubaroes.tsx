import { useOverview } from '@/hooks/useMarketData'
import { useSparkline } from '@/hooks/useSparkline'
import { Spinner } from '@/components/ui/Spinner'
import { Badge } from '@/components/ui/Badge'
import { Sparkline } from '@/components/ui/Sparkline'
import type { LiquidationData } from '@/types/market'

// ── Helpers ──────────────────────────────────────────────────────────────────

function fmt(v: number | null | undefined, prefix = '$'): string {
  if (v == null) return '—'
  if (Math.abs(v) >= 1e9) return `${prefix}${(v / 1e9).toFixed(2)}B`
  if (Math.abs(v) >= 1e6) return `${prefix}${(v / 1e6).toFixed(1)}M`
  return `${prefix}${v.toLocaleString()}`
}

function pct(v: number | null | undefined): JSX.Element {
  if (v == null) return <span className="text-muted">—</span>
  return (
    <span className={v >= 0 ? 'text-bull' : 'text-bear'}>
      {v >= 0 ? '+' : ''}{v.toFixed(2)}%
    </span>
  )
}

// ── Sub-components ────────────────────────────────────────────────────────────

function LiqCard({ symbol, data }: { symbol: string; data: LiquidationData | null }) {
  if (!data) return (
    <div className="bg-surface border border-border rounded-lg p-3">
      <p className="text-xs text-muted mb-1">Liquidações {symbol} 24h</p>
      <p className="text-muted text-sm">Sem dados</p>
    </div>
  )

  const exchanges = Object.entries(data.exchanges ?? {})
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)

  return (
    <div className="bg-surface border border-border rounded-lg p-3">
      <p className="text-xs text-muted uppercase tracking-wide mb-2">Liquidações {symbol} 24h</p>
      <div className="flex gap-4 mb-2">
        <div>
          <p className="text-xs text-secondary">Longs</p>
          <p className="text-bull font-medium text-sm">{fmt(data.long_24h)}</p>
        </div>
        <div>
          <p className="text-xs text-secondary">Shorts</p>
          <p className="text-bear font-medium text-sm">{fmt(data.short_24h)}</p>
        </div>
        <div>
          <p className="text-xs text-secondary">Total</p>
          <p className="font-medium text-sm">{fmt(data.total_24h)}</p>
        </div>
      </div>
      {exchanges.length > 0 && (
        <div className="flex flex-wrap gap-x-3 gap-y-0.5">
          {exchanges.map(([ex, val]) => (
            <span key={ex} className="text-xs text-muted">
              {ex}: {fmt(val)}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

function BtcEthCard({
  label,
  symbol,
  price,
  change,
  context,
  trend,
  regime,
  score,
}: {
  label: string
  symbol: string
  price: number | null
  change: number | null
  context: string | null
  trend?: string | null
  regime?: string | null
  score: number | null
}) {
  const { data: spark } = useSparkline(symbol)

  return (
    <div className="bg-surface border border-border rounded-lg p-4 flex flex-col gap-2">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs text-muted uppercase tracking-wide mb-0.5">{label}</p>
          <p className="text-2xl font-bold tabular-nums">
            {price != null ? `$${price.toLocaleString()}` : '—'}
          </p>
          <div className="text-sm mt-0.5">{pct(change)}</div>
        </div>
        <div className="text-right space-y-1">
          {context  && <div><Badge value={context} /></div>}
          {trend    && <div><Badge value={trend} /></div>}
          {regime   && <div><Badge value={regime} /></div>}
          {score != null && (
            <p className="text-xs text-secondary">score {score.toFixed(0)}</p>
          )}
        </div>
      </div>
      {spark && spark.length >= 2 && (
        <div className="mt-1">
          <Sparkline data={spark} width={200} height={36} />
        </div>
      )}
    </div>
  )
}

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function MapaTubaroes() {
  const { data, isLoading, error } = useOverview()

  if (isLoading) return <div className="flex justify-center py-20"><Spinner size="lg" /></div>
  if (error)     return <p className="text-bear text-sm">Erro ao carregar overview.</p>
  if (!data)     return null

  const sectors = data.dominance?.top_sectors ?? []

  return (
    <div className="space-y-5 max-w-5xl">
      <h1 className="text-lg font-semibold">Mapa dos Tubarões</h1>

      {/* Regime + Sentimento */}
      <div className="grid grid-cols-3 gap-3">
        {data.regime && (['btc', 'eth'] as const).map((sym) => {
          const r = data.regime![sym]
          return (
            <div key={sym} className="bg-surface border border-border rounded-lg p-3">
              <p className="text-xs text-muted uppercase tracking-wide mb-1">{sym.toUpperCase()} Regime</p>
              <div className="flex items-center gap-2">
                <Badge value={r.regime} />
                <span className="text-xs text-secondary">{(r.confidence * 100).toFixed(0)}% conf.</span>
              </div>
            </div>
          )
        })}
        {data.sentiment && (
          <div className="bg-surface border border-border rounded-lg p-3">
            <p className="text-xs text-muted uppercase tracking-wide mb-1">Sentimento</p>
            <p className="font-medium text-sm">{data.sentiment.classification}</p>
            <p className="text-xs text-secondary">{data.sentiment.value} / 100</p>
          </div>
        )}
      </div>

      {/* BTC / ETH */}
      <div className="grid grid-cols-2 gap-3">
        <BtcEthCard
          label="Bitcoin"
          symbol="BTCUSDT"
          price={data.btc.price}
          change={data.btc.change_24h}
          context={data.btc.context}
          trend={data.btc.trend}
          regime={data.btc.local_regime}
          score={data.btc.score}
        />
        <BtcEthCard
          label="Ethereum"
          symbol="ETHUSDT"
          price={data.eth.price}
          change={data.eth.change_24h}
          context={data.eth.context}
          score={data.eth.score}
        />
      </div>

      {/* Liquidações */}
      <div className="grid grid-cols-2 gap-3">
        <LiqCard symbol="BTC" data={data.btc.liquidations ?? null} />
        <LiqCard symbol="ETH" data={data.eth.liquidations ?? null} />
      </div>

      {/* Dominância + Setores */}
      {data.dominance && (
        <div className="bg-surface border border-border rounded-lg p-4">
          <p className="text-xs text-muted uppercase tracking-wide mb-3">Dominância</p>
          <div className="flex gap-6 mb-3">
            <div>
              <p className="text-xs text-secondary">BTC</p>
              <p className="text-lg font-bold">{data.dominance.btc_pct.toFixed(1)}%</p>
            </div>
            <div>
              <p className="text-xs text-secondary">ETH</p>
              <p className="text-lg font-bold">{data.dominance.eth_pct.toFixed(1)}%</p>
            </div>
          </div>
          {sectors.length > 0 && (
            <>
              <p className="text-xs text-muted mb-2">Rotação Setorial</p>
              <div className="flex flex-wrap gap-2">
                {sectors.slice(0, 6).map((s) => (
                  <div key={s.id} className="bg-bg3 rounded px-2 py-1 text-xs">
                    <span className="text-secondary">{s.name}</span>
                    <span className={`ml-1.5 ${s.change_24h >= 0 ? 'text-bull' : 'text-bear'}`}>
                      {s.change_24h >= 0 ? '+' : ''}{s.change_24h.toFixed(1)}%
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {/* Volume anomalias */}
      {data.volume_anomalies.length > 0 && (
        <div className="bg-surface border border-border rounded-lg p-4">
          <p className="text-xs text-muted uppercase tracking-wide mb-3">Anomalias de Volume</p>
          <div className="space-y-1.5">
            {data.volume_anomalies.map((a) => (
              <div key={a.symbol} className="flex items-center gap-4 text-sm">
                <span className="font-medium w-16">{a.symbol.replace('USDT', '')}</span>
                <span className="text-caution font-medium w-12">{a.ratio.toFixed(1)}×</span>
                <span className="w-20">{a.price != null ? `$${a.price.toLocaleString()}` : '—'}</span>
                <span>{pct(a.change_24h)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
