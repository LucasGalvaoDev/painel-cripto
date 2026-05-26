import { useState, useMemo } from 'react'
import { ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react'
import { useForcaRelativa, usePrefetchAllTfs } from '@/hooks/useMarketData'
import { useSparkline } from '@/hooks/useSparkline'
import { Spinner } from '@/components/ui/Spinner'
import { Badge } from '@/components/ui/Badge'
import { Sparkline } from '@/components/ui/Sparkline'
import { OperarAtivo } from '@/components/ui/OperarAtivo'
import { FilterPanel } from '@/components/ui/FilterPanel'
import { applyFilters, defaultFilters } from '@/lib/filters'
import type { AssetFilters } from '@/lib/filters'
import type { AssetSnapshot, Timeframe } from '@/types/market'

const TIMEFRAMES: Timeframe[] = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']
const PAGE_SIZE = 50

type SortDir = 'asc' | 'desc'
type SortKey = 'symbol' | 'force_vs_btc' | 'rsi' | 'funding' | 'vol_ratio' | 'oi_delta' | 'lsr'

function SparkCell({ symbol, tf }: { symbol: string; tf: Timeframe }) {
  const { data } = useSparkline(symbol, tf, 30)
  return data
    ? <Sparkline data={data} width={70} height={28} />
    : <span className="text-muted text-xs">—</span>
}

function SortIcon({ active, dir }: { active: boolean; dir: SortDir }) {
  if (!active) return <ChevronsUpDown size={10} className="text-muted ml-0.5" />
  return dir === 'asc'
    ? <ChevronUp size={10} className="text-teal ml-0.5" />
    : <ChevronDown size={10} className="text-teal ml-0.5" />
}

function Th({ col, label, sort, onSort, right }: {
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
        {label}<SortIcon active={sort.key === col} dir={sort.dir} />
      </span>
    </th>
  )
}

function Row({ a, tf }: { a: AssetSnapshot; tf: Timeframe }) {
  const rsi   = a.rsi_tf[tf]
  const frPct = a.funding?.rate != null ? a.funding.rate * 100 : null
  const force = a.force_vs_btc

  return (
    <tr className="hover:bg-white/[0.03] transition-colors">
      <td className="py-2.5 pr-3 font-medium">{a.symbol.replace('USDT', '')}</td>
      <td className={`py-2.5 pr-3 text-right tabular-nums font-medium text-sm ${
        force == null ? 'text-muted' : force >= 0 ? 'text-bull' : 'text-bear'
      }`}>
        {force != null ? `${force >= 0 ? '+' : ''}${force.toFixed(2)}%` : '—'}
      </td>
      <td className="py-2.5 pr-3"><Badge value={a.context} /></td>
      <td className={`py-2.5 pr-3 text-right tabular-nums text-xs ${
        rsi == null ? 'text-muted' : rsi >= 70 ? 'text-bear' : rsi <= 30 ? 'text-bull' : 'text-secondary'
      }`}>
        {rsi != null ? rsi.toFixed(1) : '—'}
      </td>
      <td className={`py-2.5 pr-3 text-right tabular-nums text-xs ${
        a.oi_delta == null ? 'text-muted' :
        a.oi_delta > 0 ? 'text-bull' : 'text-bear'
      }`}>
        {a.oi_delta != null
          ? `${a.oi_delta > 0 ? '↑' : '↓'} ${Math.abs(a.oi_delta).toFixed(1)}%`
          : '—'}
      </td>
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
      <td className={`py-2.5 pr-3 text-right tabular-nums text-xs ${
        frPct == null ? 'text-muted' :
        frPct > 0.05 ? 'text-bear' :
        frPct < -0.01 ? 'text-bull' : 'text-secondary'
      }`}>
        {frPct != null ? `${frPct >= 0 ? '+' : ''}${frPct.toFixed(4)}%` : '—'}
      </td>
      <td className={`py-2.5 pr-3 text-right tabular-nums text-xs ${
        a.vol_ratio == null ? 'text-muted' :
        a.vol_ratio >= 2 ? 'text-caution' : 'text-secondary'
      }`}>
        {a.vol_ratio != null ? `${a.vol_ratio.toFixed(1)}×` : '—'}
      </td>
      <td className="py-2.5 pr-3">
        <SparkCell symbol={a.symbol} tf={tf} />
      </td>
      <td className="py-2.5"><OperarAtivo symbol={a.symbol} /></td>
    </tr>
  )
}

export default function ForcaRelativa() {
  const [tf, setTf]           = useState<Timeframe>('1h')
  const [page, setPage]       = useState(1)
  const [sort, setSort]       = useState<{ key: SortKey; dir: SortDir }>({ key: 'force_vs_btc', dir: 'desc' })
  const [filters, setFilters] = useState<AssetFilters>(defaultFilters)
  usePrefetchAllTfs('forca-relativa')

  const { data, isLoading, error } = useForcaRelativa(tf)

  const onSort = (key: SortKey) => {
    setSort((prev) => prev.key === key
      ? { key, dir: prev.dir === 'asc' ? 'desc' : 'asc' }
      : { key, dir: 'desc' })
    setPage(1)
  }

  const rows = useMemo(() => {
    const filtered = applyFilters(data ?? [], filters, tf)
    return [...filtered].sort((a, b) => {
      let av: number | string
      let bv: number | string
      switch (sort.key) {
        case 'symbol':      av = a.symbol; bv = b.symbol; break
        case 'force_vs_btc': av = a.force_vs_btc ?? -Infinity; bv = b.force_vs_btc ?? -Infinity; break
        case 'rsi':         av = a.rsi_tf[tf] ?? -Infinity; bv = b.rsi_tf[tf] ?? -Infinity; break
        case 'funding':     av = a.funding?.rate ?? -Infinity; bv = b.funding?.rate ?? -Infinity; break
        case 'vol_ratio':   av = a.vol_ratio ?? -Infinity; bv = b.vol_ratio ?? -Infinity; break
        case 'oi_delta':    av = a.oi_delta ?? -Infinity; bv = b.oi_delta ?? -Infinity; break
        case 'lsr':         av = a.lsr?.ratio ?? -Infinity; bv = b.lsr?.ratio ?? -Infinity; break
        default:            av = 0; bv = 0
      }
      if (typeof av === 'string')
        return sort.dir === 'asc' ? av.localeCompare(bv as string) : (bv as string).localeCompare(av)
      return sort.dir === 'asc' ? av - (bv as number) : (bv as number) - av
    })
  }, [data, sort, filters, tf])

  const visible = rows.slice(0, page * PAGE_SIZE)
  const hasMore = visible.length < rows.length

  return (
    <div className="space-y-4 max-w-5xl">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">
          Força Relativa vs BTC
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

      {/* Filtros */}
      <div className="px-1">
        <FilterPanel filters={filters} onChange={(f) => { setFilters(f); setPage(1) }} />
      </div>

      <div className="bg-surface border border-border rounded-lg p-4">
        {isLoading && <div className="flex justify-center py-10"><Spinner /></div>}
        {error     && <p className="text-bear text-sm">Erro ao carregar dados.</p>}
        {data && (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-muted border-b border-border">
                    <Th col="symbol"       label="Ativo"    sort={sort} onSort={onSort} />
                    <Th col="force_vs_btc" label="Δ vs BTC" sort={sort} onSort={onSort} right />
                    <th className="pb-2 pr-3">Contexto</th>
                    <Th col="rsi"          label="RSI"      sort={sort} onSort={onSort} right />
                    <Th col="oi_delta"     label="OI Δ"     sort={sort} onSort={onSort} right />
                    <Th col="lsr"          label="L/S"      sort={sort} onSort={onSort} right />
                    <Th col="funding"      label="Funding"  sort={sort} onSort={onSort} right />
                    <Th col="vol_ratio"    label="Vol ×"    sort={sort} onSort={onSort} right />
                    <th className="pb-2 pr-3">Gráfico</th>
                    <th className="pb-2">Ação</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40">
                  {visible.map((a) => <Row key={a.symbol} a={a} tf={tf} />)}
                </tbody>
              </table>
              {rows.length === 0 && (
                <p className="text-muted text-sm py-6 text-center">Sem dados disponíveis.</p>
              )}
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
