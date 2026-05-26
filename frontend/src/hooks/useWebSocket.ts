import { useEffect, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useMarketStore } from '@/store/marketStore'
import type { AssetSnapshot, MarketOverview, Timeframe, WsMessage } from '@/types/market'

const BASE_DELAY = 1_000
const MAX_DELAY  = 60_000

const RANGE_PHASES = new Set(['RANGE', 'ACCUMULATION_HINT', 'DISTRIBUTION_HINT'])

interface FullSnapshotPayload {
  snapshots: Partial<Record<string, AssetSnapshot[]>>
  overview:  MarketOverview | null
}

async function decompressGzip(b64: string): Promise<FullSnapshotPayload> {
  const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))
  const ds = new DecompressionStream('gzip')
  const writer = ds.writable.getWriter()
  writer.write(bytes)
  writer.close()
  const buf = await new Response(ds.readable).arrayBuffer()
  return JSON.parse(new TextDecoder().decode(buf)) as FullSnapshotPayload
}

export function useWebSocket() {
  const qc           = useQueryClient()
  const setStatus    = useMarketStore((s) => s.setStatus)
  const setTickers   = useMarketStore((s) => s.setTickers)
  const setSnapshots = useMarketStore((s) => s.setSnapshots)

  const ws     = useRef<WebSocket | null>(null)
  const delay  = useRef(BASE_DELAY)
  const timer  = useRef<ReturnType<typeof setTimeout> | null>(null)
  const active = useRef(true)

  useEffect(() => {
    function connect() {
      if (!active.current) return

      setStatus('connecting')
      const wsBase = import.meta.env.VITE_WS_URL
        ? (import.meta.env.VITE_WS_URL as string).replace(/\/$/, '')
        : `${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}`
      const socket = new WebSocket(`${wsBase}/ws/live`)
      ws.current = socket

      socket.onopen = () => {
        delay.current = BASE_DELAY
        setStatus('connected')
      }

      socket.onmessage = async (ev) => {
        try {
          const msg = JSON.parse(ev.data as string) as WsMessage

          if (msg.type === 'tickers') {
            setTickers(msg.data)
            return
          }

          if (msg.type === 'scores') {
            setSnapshots(msg.data)
            return
          }

          if (msg.type === 'full_snapshot') {
            const payload = await decompressGzip(msg.data)

            for (const [tf, assets] of Object.entries(payload.snapshots)) {
              if (!assets) continue

              // Tabela de Ativos — todos os ativos
              qc.setQueryData(['assets', tf], assets)

              // Força Relativa — filtrado e ordenado por force_vs_btc desc
              qc.setQueryData(
                ['forca-relativa', tf],
                assets
                  .filter((a) => a.force_vs_btc != null)
                  .sort((a, b) => (b.force_vs_btc ?? 0) - (a.force_vs_btc ?? 0)),
              )

              // Gatilho Long — RSI ≥ 60 no TF, top 20 por RSI desc
              qc.setQueryData(
                ['gatilho', 'long', tf],
                assets
                  .filter((a) => (a.rsi_tf[tf as Timeframe] ?? 0) >= 60)
                  .sort((a, b) => (b.rsi_tf[tf as Timeframe] ?? 0) - (a.rsi_tf[tf as Timeframe] ?? 0))
                  .slice(0, 20),
              )

              // Gatilho Short — RSI ≤ 40 no TF, top 20 por RSI asc
              qc.setQueryData(
                ['gatilho', 'short', tf],
                assets
                  .filter((a) => (a.rsi_tf[tf as Timeframe] ?? 100) <= 40)
                  .sort((a, b) => (a.rsi_tf[tf as Timeframe] ?? 100) - (b.rsi_tf[tf as Timeframe] ?? 100))
                  .slice(0, 20),
              )

              // Gatilho Lateral — fases de range, top 20 por quality
              qc.setQueryData(
                ['gatilho', 'lateral', tf],
                assets
                  .filter((a) => RANGE_PHASES.has(a.phase))
                  .sort((a, b) => b.quality - a.quality)
                  .slice(0, 20),
              )
            }

            if (payload.overview) {
              qc.setQueryData(['overview'], payload.overview)
            }

            // Mantém Zustand store sincronizado (componentes que usam useMarketStore)
            const snaps1h = payload.snapshots['1h']
            if (snaps1h) {
              setSnapshots(Object.fromEntries(snaps1h.map((s) => [s.symbol, s])))
            }
          }
        } catch { /* ignora frames malformados */ }
      }

      socket.onclose = () => {
        setStatus('disconnected')
        if (!active.current) return
        timer.current = setTimeout(() => {
          delay.current = Math.min(delay.current * 2, MAX_DELAY)
          connect()
        }, delay.current)
      }

      socket.onerror = () => socket.close()
    }

    connect()

    return () => {
      active.current = false
      if (timer.current) clearTimeout(timer.current)
      ws.current?.close()
    }
  }, [setStatus, setTickers, setSnapshots, qc])
}
