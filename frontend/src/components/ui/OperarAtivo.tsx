import { useState } from 'react'
import { ExternalLink, X } from 'lucide-react'

interface OperarAtivoProps {
  symbol: string
}

export function OperarAtivo({ symbol }: OperarAtivoProps) {
  const [open, setOpen] = useState(false)
  const base = symbol.replace(/USDT$|BUSD$/, '')
  const url  = `https://www.binance.com/en/futures/${base}USDT`

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="px-2 py-0.5 text-xs rounded bg-teal/10 text-teal border border-teal/20 hover:bg-teal/20 transition-colors"
      >
        Operar
      </button>

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60"
          onClick={() => setOpen(false)}
        >
          <div
            className="bg-bg2 border border-border rounded-xl p-6 w-80 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-3">
              <span className="font-semibold">{base}/USDT Perp</span>
              <button onClick={() => setOpen(false)} className="text-muted hover:text-primary p-1">
                <X size={14} />
              </button>
            </div>
            <p className="text-sm text-secondary mb-4">Abrir posição na Binance Futures</p>
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center justify-center gap-2 w-full py-2 rounded bg-teal/20 text-teal hover:bg-teal/30 transition-colors text-sm font-medium"
            >
              Ir para Binance <ExternalLink size={14} />
            </a>
          </div>
        </div>
      )}
    </>
  )
}
