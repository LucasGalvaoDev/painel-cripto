import { useState, useMemo, memo } from 'react'
import { ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react'
import { useAssets, usePrefetchAllTfs } from '@/hooks/useMarketData'
import { Spinner } from '@/components/ui/Spinner'
import { Badge } from '@/components/ui/Badge'
import { OperarAtivo } from '@/components/ui/OperarAtivo'
import { FilterPanel } from '@/components/ui/FilterPanel'
import { useMarketStore } from '@/store/marketStore'
import { applyFilters, defaultFilters } from '@/lib/filters'
import type { AssetFilters } from '@/lib/filters'
import type { AssetSnapshot, Timeframe } from '@/types/market'

const TIMEFRAMES: Timeframe[] = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']
const PAGE_SIZE = 50

type Tab     = 'overview' | 'long' | 'short'
type SortDir = 'asc' | 'desc'
type SortKey =
  | 'symbol' | 'price' | 'change_24h' | 'score' | 'oi' | 'lsr' | 'oi_delta' | 'force_vs_btc'
  | 'rsi_1m' | 'rsi_5m' | 'rsi_15m' | 'rsi_30m' | 'rsi_1h' | 'rsi_4h' | 'rsi_1d'

function rsiColor(v: number | null | undefined) {
  if (v == null) return 'text-muted'
  if (v >= 70)   return 'text-bear'
  if (v >= 60)   return 'text-caution'
  if (v <= 30)   return 'text-bull'
  if (v <= 40)   return 'text-teal'
  return 'text-secondary'
}

function sortValue(
  a: AssetSnapshot,
  key: SortKey,
  livePrice: (s: string) => number | undefined,
): number | string {
  switch (key) {
    case 'symbol':      return a.symbol
    case 'price':       return livePrice(a.symbol) ?? a.price ?? 0
    case 'change_24h':  return a.change_24h ?? -Infinity
    case 'score':       return a.score
    case 'oi':          return a.oi?.oi_usdt ?? -Infinity
    case 'lsr':         return a.lsr?.ratio ?? -Infinity
    case 'oi_delta':    return a.oi_delta ?? -Infinity
    case 'force_vs_btc': return a.force_vs_btc ?? -Infinity
    case 'rsi_1m':      return a.rsi_tf['1m']  ?? -Infinity
    case 'rsi_5m':      return a.rsi_tf['5m']  ?? -Infinity
    case 'rsi_15m':     return a.rsi_tf['15m'] ?? -Infinity
    case 'rsi_30m':     return a.rsi_tf['30m'] ?? -Infinity
    case 'rsi_1h':      return a.rsi_tf['1h']  ?? -Infinity
    case 'rsi_4h':      return a.rsi_tf['4h']  ?? -Infinity
    case 'rsi_1d':      return a.rsi_tf['1d']  ?? -Infinity
    default:            return 0
  }
}

// ── Sortable header ───────────────────────────────────────────────────────────

function SortIcon({ col, sort }: { col: SortKey; sort: { key: SortKey; dir: SortDir } }) {
  if (sort.key !== col) return <ChevronsUpDown size={10} className="text-muted ml-0.5" />
  return sort.dir === 'asc'
    ? <ChevronUp size={10} className="text-teal ml-0.5" />
    : <ChevronDown size={10} className="text-teal ml-0.5" />
}

function Th({
  col, label, sort, onSort, right,
}: {
  col: SortKey; label: string
  sort: { key: SortKey; dir: SortDir }
  onSort: (k: SortKey) => void
  right?: boolean
}) {
  return (
    <th
      className={`pb-2 pr-3 cursor-pointer select-none hover:text-primary transition-colors whitespace-nowrap ${right ? 'text-right' : ''}`}
      onClick={() => onSort(col)}
    >
      <span className="inline-flex items-center gap-0">
        {label}<SortIcon col={col} sort={sort} />
      </span>
    </th>
  )
}

// ── Memoized table row ────────────────────────────────────────────────────────

interface RowProps {
  a: AssetSnapshot
  livePrice: number | undefined
}

const AssetRow = memo(function AssetRow({ a, livePrice }: RowProps) {
  const displayPrice = livePrice ?? a.price

  return (
    <tr className="hover:bg-white/[0.03] transition-colors">
      <td className="py-2 pr-3 font-medium whitespace-nowrap">{a.symbol.replace('USDT', '')}</td>
      <td className="py-2 pr-3 tabular-nums whitespace-nowrap">
        {displayPrice != null ? `$${displayPrice.toLocaleString()}` : '—'}
      </td>
      <td className={`py-2 pr-3 text-right tabular-nums ${(a.change_24h ?? 0) >= 0 ? 'text-bull' : 'text-bear'}`}>
        {a.change_24h != null
          ? `${a.change_24h >= 0 ? '+' : ''}${a.change_24h.toFixed(2)}%`
          : '—'}
      </td>
      <td className="py-2 pr-3 text-right tabular-nums">{a.score.toFixed(0)}</td>
      <td className="py-2 pr-3"><Badge value={a.context} /></td>
      <td className={`py-2 pr-3 text-right tabular-nums text-xs ${
        a.oi_delta == null ? 'text-muted' :
        a.oi_delta > 0 ? 'text-bull' : 'text-bear'
      }`}>
        {a.oi_delta != null
          ? `${a.oi_delta > 0 ? '↑' : '↓'}${Math.abs(a.oi_delta).toFixed(1)}%`
          : a.oi?.oi_usdt != null ? `$${(a.oi.oi_usdt / 1e9).toFixed(2)}B` : '—'}
      </td>
      <td className={`py-2 pr-3 text-right tabular-nums text-xs ${
        a.lsr == null ? 'text-muted' :
        a.lsr.ratio > 1.2 ? 'text-bear' :
        a.lsr.ratio < 0.8 ? 'text-bull' : 'text-secondary'
      }`}>
        {a.lsr?.ratio != null
          ? `${a.lsr_delta != null ? (a.lsr_delta > 0 ? '↑' : '↓') : ''}${a.lsr.ratio.toFixed(2)}`
          : '—'}
      </td>
      <td className={`py-2 pr-3 text-right tabular-nums text-xs ${
        a.force_vs_btc == null ? 'text-muted' :
        a.force_vs_btc > 0 ? 'text-bull' : 'text-bear'
      }`}>
        {a.force_vs_btc != null
          ? `${a.force_vs_btc >= 0 ? '+' : ''}${a.force_vs_btc.toFixed(1)}%`
          : '—'}
      </td>
      {TIMEFRAMES.map((t) => {
        const v = a.rsi_tf[t]
        return (
          <td key={t} className={`py-2 pr-3 text-right tabular-nums text-xs ${rsiColor(v)}`}>
            {v != null ? v.toFixed(1) : '—'}
          </td>
        )
      })}
      <td className="py-2"><OperarAtivo symbol={a.symbol} /></td>
    </tr>
  )
})

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function TabelaAtivos() {
  const [tab, setTab]       = useState<Tab>('overview')
  const [tf, setTf]         = useState<Timeframe>('1h')
  const [search, setSearch] = useState('')
  const [sort, setSort]     = useState<{ key: SortKey; dir: SortDir }>({ key: 'score', dir: 'desc' })
  const [page, setPage]     = useState(1)
  const [filters, setFilters] = useState<AssetFilters>(defaultFilters)
  usePrefetchAllTfs('assets')

  const { data, isLoading, error } = useAssets(tf)
  const livePrice = useMarketStore((s) => s.price)

  const onSort = (key: SortKey) => {
    setSort((prev) => prev.key === key
      ? { key, dir: prev.dir === 'desc' ? 'asc' : 'desc' }
      : { key, dir: 'desc' })
    setPage(1)
  }

  const rows = useMemo(() => {
    if (!data) return []
    let items = data.filter((a) => {
      if (tab === 'long')  return (a.rsi_tf[tf] ?? 0) >= 60
      if (tab === 'short') return (a.rsi_tf[tf] ?? 100) <= 40
      return true
    })
    items = applyFilters(items, filters, tf)
    if (search) {
      const q = search.toLowerCase()
      items = items.filter((a) => a.symbol.toLowerCase().includes(q))
    }
    return [...items].sort((a, b) => {
      const av = sortValue(a, sort.key, livePrice)
      const bv = sortValue(b, sort.key, livePrice)
      if (typeof av === 'string' && typeof bv === 'string')
        return sort.dir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av)
      return sort.dir === 'asc' ? (av as number) - (bv as number) : (bv as number) - (av as number)
    })
  }, [data, tab, search, sort, livePrice, filters, tf])

  const visible   = rows.slice(0, page * PAGE_SIZE)
  const hasMore   = visible.length < rows.length

  return (
    <div className="space-y-4 max-w-full">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">
          Tabela de Ativos
          {rows.length > 0 && (
            <span className="ml-2 text-sm text-muted font-normal">{rows.length} ativos</span>
          )}
        </h1>
        <div className="flex gap-1">
          {TIMEFRAMES.map((t) => (
            <button
              key={t}
              onClick={() => { setTf(t); setPage(1) }}
              className={`px-2.5 py-1 rounded text-xs transition-colors ${
                tf === t ? 'bg-teal/20 text-teal' : 'text-secondary hover:text-primary'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="flex gap-0 border-b border-border flex-1">
          {([
            { id: 'overview', label: 'Overview' },
            { id: 'long',     label: 'Long (RSI>60)' },
            { id: 'short',    label: 'Short (RSI<40)' },
          ] as { id: Tab; label: string }[]).map(({ id, label }) => (
            <button
              key={id}
              onClick={() => { setTab(id); setPage(1) }}
              className={`px-4 py-2 text-sm transition-colors border-b-2 -mb-px ${
                tab === id
                  ? 'border-teal text-teal'
                  : 'border-transparent text-secondary hover:text-primary'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <input
          type="text"
          placeholder="Buscar…"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          className="px-3 py-1.5 rounded bg-surface border border-border text-sm text-primary placeholder-muted focus:outline-none focus:border-teal/50 w-36"
        />
      </div>

      {/* Painel de filtros */}
      <div className="px-1">
        <FilterPanel filters={filters} onChange={(f) => { setFilters(f); setPage(1) }} />
      </div>

      <div className="bg-surface border border-border rounded-lg p-4">
        {isLoading && <div className="flex justify-center py-10"><Spinner /></div>}
        {error     && <p className="text-bear text-sm">Erro ao carregar ativos.</p>}
        {!isLoading && !error && (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-muted border-b border-border">
                    <Th col="symbol"      label="Ativo"     sort={sort} onSort={onSort} />
                    <Th col="price"       label="Preço"     sort={sort} onSort={onSort} />
                    <Th col="change_24h"  label="24h%"      sort={sort} onSort={onSort} right />
                    <Th col="score"       label="Score"     sort={sort} onSort={onSort} right />
                    <th className="pb-2 pr-3 text-xs text-muted">Contexto</th>
                    <Th col="oi_delta"    label="OI Δ"      sort={sort} onSort={onSort} right />
                    <Th col="lsr"         label="L/S"       sort={sort} onSort={onSort} right />
                    <Th col="force_vs_btc" label="vs BTC"   sort={sort} onSort={onSort} right />
                    {TIMEFRAMES.map((t) => (
                      <Th
                        key={t}
                        col={`rsi_${t}` as SortKey}
                        label={`RSI ${t}`}
                        sort={sort}
                        onSort={onSort}
                        right
                      />
                    ))}
                    <th className="pb-2">Ação</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40">
                  {visible.map((a) => (
                    <AssetRow key={a.symbol} a={a} livePrice={livePrice(a.symbol)} />
                  ))}
                  {rows.length === 0 && (
                    <tr>
                      <td colSpan={100} className="py-8 text-center text-muted text-sm">
                        Nenhum ativo encontrado.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
            {hasMore && (
              <div className="mt-3 text-center">
                <button
                  onClick={() => setPage((p) => p + 1)}
                  className="px-4 py-1.5 text-xs rounded bg-surface border border-border text-secondary hover:text-primary transition-colors"
                >
                  Mostrar mais ({rows.length - visible.length} restantes)
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
