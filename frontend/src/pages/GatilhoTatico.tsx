import { useState, useMemo } from 'react'
import { ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react'
import {
  useGatilhoLong,
  useGatilhoShort,
  useGatilhoLateral,
  useAssets,
  useOverview,
  usePrefetchAllTfs,
} from '@/hooks/useMarketData'
import { Spinner } from '@/components/ui/Spinner'
import { Badge } from '@/components/ui/Badge'
import { OperarAtivo } from '@/components/ui/OperarAtivo'
import { ThumbsRating } from '@/components/ui/ThumbsRating'
import { DiaryField } from '@/components/ui/DiaryField'
import { FilterPanel } from '@/components/ui/FilterPanel'
import { applyFilters, defaultFilters } from '@/lib/filters'
import type { AssetFilters } from '@/lib/filters'
import type { AssetSnapshot, Timeframe } from '@/types/market'

const TIMEFRAMES: Timeframe[] = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']

type Tab = 'long' | 'short' | 'lateral' | 'sentimentum'
type SortDir = 'asc' | 'desc'
type StdSort = 'symbol' | 'rsi' | 'oi_delta' | 'lsr' | 'score' | 'funding' | 'force_vs_btc'
type LatSort = 'symbol' | 'quality' | 'bb_width' | 'score'

// ── Helpers ───────────────────────────────────────────────────────────────────

function rsiColor(v: number | null | undefined) {
  if (v == null) return 'text-muted'
  if (v >= 70)   return 'text-bear'
  if (v >= 60)   return 'text-caution'
  if (v <= 30)   return 'text-bull'
  if (v <= 40)   return 'text-teal'
  return 'text-secondary'
}

function ScoreBar({ score }: { score: number }) {
  const color = score >= 70 ? 'bg-bull' : score <= 40 ? 'bg-bear' : 'bg-caution'
  return (
    <div className="flex items-center gap-1.5 min-w-[80px]">
      <div className="flex-1 h-1.5 rounded bg-border overflow-hidden">
        <div className={`h-full rounded ${color} transition-all`} style={{ width: `${score ?? 0}%` }} />
      </div>
      <span className="text-xs tabular-nums w-7 text-right">{(score ?? 0).toFixed(0)}</span>
    </div>
  )
}

function SortIcon({ active, dir }: { active: boolean; dir: SortDir }) {
  if (!active) return <ChevronsUpDown size={10} className="text-muted ml-0.5" />
  return dir === 'asc'
    ? <ChevronUp size={10} className="text-teal ml-0.5" />
    : <ChevronDown size={10} className="text-teal ml-0.5" />
}

function Th<K extends string>({
  col, label, sort, onSort, right,
}: {
  col: K; label: string
  sort: { key: K; dir: SortDir }
  onSort: (k: K) => void
  right?: boolean
}) {
  return (
    <th
      className={`pb-2 pr-3 cursor-pointer select-none hover:text-primary transition-colors whitespace-nowrap ${right ? 'text-right' : ''}`}
      onClick={() => onSort(col)}
    >
      <span className="inline-flex items-center gap-0">
        {label}<SortIcon active={sort.key === col} dir={sort.dir} />
      </span>
    </th>
  )
}

// ── Long/Short table ──────────────────────────────────────────────────────────

function StandardTable({ items, tf, defaultDir }: {
  items: AssetSnapshot[]
  tf: Timeframe
  defaultDir: 'asc' | 'desc'
}) {
  const [sort, setSort] = useState<{ key: StdSort; dir: SortDir }>({ key: 'rsi', dir: defaultDir })

  const sorted = useMemo(() => {
    return [...items].sort((a, b) => {
      let av: number | string
      let bv: number | string
      switch (sort.key) {
        case 'symbol':      av = a.symbol; bv = b.symbol; break
        case 'rsi':         av = a.rsi_tf[tf] ?? -Infinity; bv = b.rsi_tf[tf] ?? -Infinity; break
        case 'oi_delta':    av = a.oi_delta ?? -Infinity; bv = b.oi_delta ?? -Infinity; break
        case 'lsr':         av = a.lsr?.ratio ?? -Infinity; bv = b.lsr?.ratio ?? -Infinity; break
        case 'score':       av = a.score; bv = b.score; break
        case 'funding':     av = a.funding?.rate ?? -Infinity; bv = b.funding?.rate ?? -Infinity; break
        case 'force_vs_btc': av = a.force_vs_btc ?? -Infinity; bv = b.force_vs_btc ?? -Infinity; break
        default:            av = 0; bv = 0
      }
      if (typeof av === 'string')
        return sort.dir === 'asc' ? av.localeCompare(bv as string) : (bv as string).localeCompare(av)
      return sort.dir === 'asc' ? av - (bv as number) : (bv as number) - av
    })
  }, [items, sort, tf])

  const onSort = (key: StdSort) =>
    setSort((prev) => prev.key === key
      ? { key, dir: prev.dir === 'asc' ? 'desc' : 'asc' }
      : { key, dir: key === 'rsi' ? defaultDir : 'desc' })

  if (!sorted.length) return <p className="text-muted text-sm py-8 text-center">Nenhum ativo.</p>

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-muted border-b border-border">
            <Th col="symbol"      label="Ativo"       sort={sort} onSort={onSort} />
            <Th col="rsi"         label={`RSI ${tf}`} sort={sort} onSort={onSort} right />
            <Th col="oi_delta"    label="OI Δ"        sort={sort} onSort={onSort} right />
            <Th col="lsr"         label="L/S"         sort={sort} onSort={onSort} right />
            <Th col="funding"     label="Funding"     sort={sort} onSort={onSort} right />
            <Th col="force_vs_btc" label="vs BTC"     sort={sort} onSort={onSort} right />
            <Th col="score"       label="Score"       sort={sort} onSort={onSort} right />
            <th className="pb-2 pr-3">Fase</th>
            <th className="pb-2 pr-3">Avaliação</th>
            <th className="pb-2 pr-3">Diário</th>
            <th className="pb-2">Ação</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border/40">
          {sorted.map((a) => {
            const rsi    = a.rsi_tf[tf]
            const frPct  = a.funding?.rate != null ? a.funding.rate * 100 : null

            return (
              <tr key={a.symbol} className="hover:bg-white/[0.03] transition-colors">
                <td className="py-2.5 pr-3 font-medium">{a.symbol.replace('USDT', '')}</td>

                {/* RSI */}
                <td className={`py-2.5 pr-3 text-right tabular-nums text-sm font-medium ${rsiColor(rsi)}`}>
                  {rsi != null ? rsi.toFixed(1) : '—'}
                </td>

                {/* OI delta */}
                <td className={`py-2.5 pr-3 text-right tabular-nums text-xs ${
                  a.oi_delta == null ? 'text-muted' :
                  a.oi_delta > 0 ? 'text-bull' : 'text-bear'
                }`}>
                  {a.oi_delta != null
                    ? `${a.oi_delta > 0 ? '↑' : '↓'} ${Math.abs(a.oi_delta).toFixed(1)}%`
                    : '—'}
                </td>

                {/* LSR ratio + direction */}
                <td className="py-2.5 pr-3 text-right tabular-nums text-xs text-secondary">
                  {a.lsr?.ratio != null ? (
                    <>
                      {a.lsr_delta != null && (
                        <span className={a.lsr_delta > 0 ? 'text-bear' : 'text-bull'}>
                          {a.lsr_delta > 0 ? '↑' : '↓'}{' '}
                        </span>
                      )}
                      {a.lsr.ratio.toFixed(2)}
                    </>
                  ) : '—'}
                </td>

                {/* Funding */}
                <td className={`py-2.5 pr-3 text-right tabular-nums text-xs ${
                  frPct == null ? 'text-muted' :
                  frPct < -0.01 ? 'text-bull' :
                  frPct > 0.05  ? 'text-bear' : 'text-secondary'
                }`}>
                  {frPct != null ? `${frPct >= 0 ? '+' : ''}${frPct.toFixed(4)}%` : '—'}
                </td>

                {/* Força vs BTC */}
                <td className={`py-2.5 pr-3 text-right tabular-nums text-xs ${
                  a.force_vs_btc == null ? 'text-muted' :
                  a.force_vs_btc > 0 ? 'text-bull' : 'text-bear'
                }`}>
                  {a.force_vs_btc != null
                    ? `${a.force_vs_btc >= 0 ? '+' : ''}${a.force_vs_btc.toFixed(1)}%`
                    : '—'}
                </td>

                <td className="py-2.5 pr-3"><ScoreBar score={a.score} /></td>
                <td className="py-2.5 pr-3"><Badge value={a.phase} /></td>
                <td className="py-2.5 pr-3"><ThumbsRating symbol={a.symbol} /></td>
                <td className="py-2.5 pr-3"><DiaryField symbol={a.symbol} /></td>
                <td className="py-2.5"><OperarAtivo symbol={a.symbol} /></td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

// ── Lateral table (Quality + BB width) ───────────────────────────────────────

function LateralTable({ items }: { items: AssetSnapshot[] }) {
  const [sort, setSort] = useState<{ key: LatSort; dir: SortDir }>({ key: 'quality', dir: 'desc' })

  const sorted = useMemo(() => [...items].sort((a, b) => {
    let av: number | string
    let bv: number | string
    switch (sort.key) {
      case 'symbol':   av = a.symbol; bv = b.symbol; break
      case 'quality':  av = a.quality; bv = b.quality; break
      case 'bb_width': av = a.bb_width ?? Infinity; bv = b.bb_width ?? Infinity; break
      case 'score':    av = a.score; bv = b.score; break
      default:         av = 0; bv = 0
    }
    if (typeof av === 'string')
      return sort.dir === 'asc' ? av.localeCompare(bv as string) : (bv as string).localeCompare(av)
    return sort.dir === 'asc' ? av - (bv as number) : (bv as number) - av
  }), [items, sort])

  const onSort = (key: LatSort) =>
    setSort((prev) => prev.key === key
      ? { key, dir: prev.dir === 'asc' ? 'desc' : 'asc' }
      : { key, dir: key === 'bb_width' ? 'asc' : 'desc' })

  if (!sorted.length) return <p className="text-muted text-sm py-8 text-center">Nenhum ativo lateral.</p>

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-muted border-b border-border">
            <Th col="symbol"   label="Ativo"      sort={sort} onSort={onSort} />
            <Th col="quality"  label="Quality"    sort={sort} onSort={onSort} right />
            <Th col="bb_width" label="Largura BB"  sort={sort} onSort={onSort} right />
            <th className="pb-2 pr-3">Zona</th>
            <th className="pb-2 pr-3">Fase</th>
            <th className="pb-2 pr-3">Playbook</th>
            <Th col="score"    label="Score"      sort={sort} onSort={onSort} right />
            <th className="pb-2 pr-3">Avaliação</th>
            <th className="pb-2 pr-3">Diário</th>
            <th className="pb-2">Ação</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border/40">
          {sorted.map((a) => (
            <tr key={a.symbol} className="hover:bg-white/[0.03] transition-colors">
              <td className="py-2.5 pr-3 font-medium">{a.symbol.replace('USDT', '')}</td>
              <td className="py-2.5 pr-3 text-right">
                <span className={`text-xs font-medium ${
                  a.quality === 100 ? 'text-bull' : a.quality === 80 ? 'text-caution' : 'text-muted'
                }`}>{a.quality}</span>
              </td>
              <td className="py-2.5 pr-3 text-right tabular-nums text-xs">
                {a.bb_width != null ? (
                  <span className={a.bb_width < 0.05 ? 'text-teal' : 'text-secondary'}>
                    {(a.bb_width * 100).toFixed(2)}%
                  </span>
                ) : '—'}
              </td>
              <td className="py-2.5 pr-3 text-secondary text-xs">{a.zone ?? '—'}</td>
              <td className="py-2.5 pr-3"><Badge value={a.phase} /></td>
              <td className="py-2.5 pr-3">
                {a.playbook ? <Badge value={a.playbook} /> : <span className="text-muted">—</span>}
              </td>
              <td className="py-2.5 pr-3"><ScoreBar score={a.score} /></td>
              <td className="py-2.5 pr-3"><ThumbsRating symbol={a.symbol} /></td>
              <td className="py-2.5 pr-3"><DiaryField symbol={a.symbol} /></td>
              <td className="py-2.5"><OperarAtivo symbol={a.symbol} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// ── Sentimentum (extremos de funding + LSR) ───────────────────────────────────

function SentimentumTable({ items }: { items: AssetSnapshot[] }) {
  if (!items.length) return <p className="text-muted text-sm py-8 text-center">Sem sinais de sentimento extremo.</p>

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-muted border-b border-border">
            <th className="pb-2 pr-3">Ativo</th>
            <th className="pb-2 pr-3">Funding</th>
            <th className="pb-2 pr-3">L/S Ratio</th>
            <th className="pb-2 pr-3">Longs%</th>
            <th className="pb-2 pr-3">Contexto</th>
            <th className="pb-2 pr-3">Score</th>
            <th className="pb-2 pr-3">Avaliação</th>
            <th className="pb-2 pr-3">Diário</th>
            <th className="pb-2">Ação</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border/40">
          {items.map((a) => {
            const fr    = a.funding?.rate
            const frPct = fr != null ? fr * 100 : null
            const lsr   = a.lsr
            return (
              <tr key={a.symbol} className="hover:bg-white/[0.03] transition-colors">
                <td className="py-2.5 pr-3 font-medium">{a.symbol.replace('USDT', '')}</td>
                <td className={`py-2.5 pr-3 tabular-nums text-xs font-medium ${
                  frPct == null ? 'text-muted' :
                  frPct > 0.05 ? 'text-bear' :
                  frPct < -0.01 ? 'text-bull' : 'text-secondary'
                }`}>
                  {frPct != null ? `${frPct >= 0 ? '+' : ''}${frPct.toFixed(4)}%` : '—'}
                </td>
                <td className="py-2.5 pr-3 tabular-nums text-xs">
                  {lsr?.ratio != null ? lsr.ratio.toFixed(2) : '—'}
                </td>
                <td className={`py-2.5 pr-3 tabular-nums text-xs ${
                  lsr == null ? 'text-muted' :
                  lsr.long_pct > 60 ? 'text-bear' :
                  lsr.long_pct < 40 ? 'text-bull' : 'text-secondary'
                }`}>
                  {lsr?.long_pct != null ? `${lsr.long_pct.toFixed(1)}%` : '—'}
                </td>
                <td className="py-2.5 pr-3"><Badge value={a.context} /></td>
                <td className="py-2.5 pr-3"><ScoreBar score={a.score} /></td>
                <td className="py-2.5 pr-3"><ThumbsRating symbol={a.symbol} /></td>
                <td className="py-2.5 pr-3"><DiaryField symbol={a.symbol} /></td>
                <td className="py-2.5"><OperarAtivo symbol={a.symbol} /></td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function GatilhoTatico() {
  const [tab, setTab]         = useState<Tab>('long')
  const [tf, setTf]           = useState<Timeframe>('1h')
  const [filters, setFilters] = useState<AssetFilters>(defaultFilters)
  usePrefetchAllTfs('gatilho')

  const long      = useGatilhoLong(tf)
  const short     = useGatilhoShort(tf)
  const lateral   = useGatilhoLateral(tf)
  const allAssets = useAssets(tf)
  const overview  = useOverview()

  const sentimentumItems = useMemo(() =>
    (allAssets.data ?? [])
      .filter((a) => {
        const fr  = a.funding?.rate
        if (fr != null && (fr > 0.0005 || fr < -0.0001)) return true
        const lsr = a.lsr?.long_pct
        if (lsr != null && (lsr > 65 || lsr < 35)) return true
        return false
      })
      .sort((a, b) =>
        Math.abs((b.funding?.rate ?? 0) * 10000) -
        Math.abs((a.funding?.rate ?? 0) * 10000)
      ),
    [allAssets.data],
  )

  const filteredLong    = useMemo(() => applyFilters(long.data ?? [],    filters, tf), [long.data,    filters, tf])
  const filteredShort   = useMemo(() => applyFilters(short.data ?? [],   filters, tf), [short.data,   filters, tf])
  const filteredLateral = useMemo(() => applyFilters(lateral.data ?? [], filters, tf), [lateral.data, filters, tf])

  const queries = {
    long:        { data: filteredLong,    isLoading: long.isLoading,    error: long.error },
    short:       { data: filteredShort,   isLoading: short.isLoading,   error: short.error },
    lateral:     { data: filteredLateral, isLoading: lateral.isLoading, error: lateral.error },
    sentimentum: { data: sentimentumItems, isLoading: allAssets.isLoading, error: allAssets.error },
  }

  const { data, isLoading, error } = queries[tab]

  return (
    <div className="space-y-4 max-w-7xl">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <h1 className="text-lg font-semibold">Gatilho Tático</h1>
          {overview.data?.sentiment && (
            <span className="text-xs text-secondary bg-surface border border-border rounded px-2 py-0.5">
              F&G {overview.data.sentiment.value} — {overview.data.sentiment.classification}
            </span>
          )}
        </div>
        <div className="flex gap-1">
          {TIMEFRAMES.map((t) => (
            <button
              key={t}
              onClick={() => setTf(t)}
              className={`px-2.5 py-1 rounded text-xs transition-colors ${
                tf === t ? 'bg-teal/20 text-teal' : 'text-secondary hover:text-primary'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-0 border-b border-border">
        {([
          { id: 'long',        label: 'Long (RSI≥60)',  color: 'hover:text-bull' },
          { id: 'short',       label: 'Short (RSI≤40)', color: 'hover:text-bear' },
          { id: 'lateral',     label: 'Lateral',        color: 'hover:text-caution' },
          { id: 'sentimentum', label: 'Sentimentum',    color: 'hover:text-violet' },
        ] as { id: Tab; label: string; color: string }[]).map(({ id, label, color }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`px-5 py-2.5 text-sm transition-colors border-b-2 -mb-px ${
              tab === id
                ? 'border-teal text-teal'
                : `border-transparent text-secondary ${color}`
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Filtros */}
      {tab !== 'sentimentum' && (
        <div className="px-1">
          <FilterPanel filters={filters} onChange={setFilters} />
        </div>
      )}

      {/* Content */}
      <div className="bg-surface border border-border rounded-lg p-4">
        {isLoading && <div className="flex justify-center py-10"><Spinner /></div>}
        {error     && <p className="text-bear text-sm">Erro ao carregar dados.</p>}
        {!isLoading && !error && data && (
          tab === 'lateral'
            ? <LateralTable items={data as AssetSnapshot[]} />
            : tab === 'sentimentum'
            ? <SentimentumTable items={data as AssetSnapshot[]} />
            : <StandardTable
                items={data as AssetSnapshot[]}
                tf={tf}
                defaultDir={tab === 'long' ? 'desc' : 'asc'}
              />
        )}
      </div>
    </div>
  )
}
