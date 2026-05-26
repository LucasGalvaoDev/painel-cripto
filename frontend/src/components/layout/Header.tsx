import { useMarketStore } from '@/store/marketStore'

const statusLabel: Record<string, string> = {
  connected:    'Conectado',
  connecting:   'Conectando…',
  disconnected: 'Desconectado',
}

const statusColor: Record<string, string> = {
  connected:    'bg-bull',
  connecting:   'bg-caution animate-pulse',
  disconnected: 'bg-bear',
}

export function Header() {
  const status = useMarketStore((s) => s.status)

  return (
    <header className="h-11 shrink-0 border-b border-border bg-surface flex items-center justify-end px-5 gap-2">
      <span className={`h-2 w-2 rounded-full ${statusColor[status]}`} />
      <span className="text-xs text-secondary">{statusLabel[status]}</span>
    </header>
  )
}
