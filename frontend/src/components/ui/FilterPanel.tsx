import { SlidersHorizontal, X } from 'lucide-react'
import type { AssetFilters } from '@/lib/filters'
import { hasActiveFilters } from '@/lib/filters'

interface Props {
  filters: AssetFilters
  onChange: (f: AssetFilters) => void
}

export function FilterPanel({ filters, onChange }: Props) {
  const set = <K extends keyof AssetFilters>(key: K, val: AssetFilters[K]) =>
    onChange({ ...filters, [key]: filters[key] === val ? 'all' : val })

  const reset = () =>
    onChange({ oiDir: 'all', lsrDir: 'all', funding: 'all', rsiRange: 'all', btcForce: 'all' })

  const active = hasActiveFilters(filters)

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs">
      <SlidersHorizontal size={12} className="text-muted shrink-0" />

      <FilterGroup label="OI">
        <Chip active={filters.oiDir === 'rising'}  onClick={() => set('oiDir', 'rising')}>↑ Subindo</Chip>
        <Chip active={filters.oiDir === 'falling'} onClick={() => set('oiDir', 'falling')}>↓ Caindo</Chip>
      </FilterGroup>

      <FilterGroup label="LSR">
        <Chip active={filters.lsrDir === 'falling'} onClick={() => set('lsrDir', 'falling')}>↓ Caindo</Chip>
        <Chip active={filters.lsrDir === 'rising'}  onClick={() => set('lsrDir', 'rising')}>↑ Subindo</Chip>
      </FilterGroup>

      <FilterGroup label="Funding">
        <Chip active={filters.funding === 'negative'} onClick={() => set('funding', 'negative')}>− Negativo</Chip>
        <Chip active={filters.funding === 'positive'} onClick={() => set('funding', 'positive')}>+ Positivo</Chip>
      </FilterGroup>

      <FilterGroup label="RSI">
        <Chip active={filters.rsiRange === 'lt40'} onClick={() => set('rsiRange', 'lt40')}>&lt; 40</Chip>
        <Chip active={filters.rsiRange === 'gt60'} onClick={() => set('rsiRange', 'gt60')}>&gt; 60</Chip>
      </FilterGroup>

      <FilterGroup label="vs BTC">
        <Chip active={filters.btcForce === 'stronger'} onClick={() => set('btcForce', 'stronger')}>↑ Mais forte</Chip>
        <Chip active={filters.btcForce === 'weaker'}   onClick={() => set('btcForce', 'weaker')}>↓ Mais fraco</Chip>
      </FilterGroup>

      {active && (
        <button
          onClick={reset}
          className="flex items-center gap-1 text-muted hover:text-primary transition-colors"
        >
          <X size={10} /> Limpar
        </button>
      )}
    </div>
  )
}

function FilterGroup({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-1">
      <span className="text-muted">{label}:</span>
      {children}
    </div>
  )
}

function Chip({ active, onClick, children }: {
  active: boolean
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      onClick={onClick}
      className={`px-2 py-0.5 rounded transition-colors border ${
        active
          ? 'bg-teal/20 text-teal border-teal/30'
          : 'text-secondary hover:text-primary border-transparent'
      }`}
    >
      {children}
    </button>
  )
}
