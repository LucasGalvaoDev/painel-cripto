import { useEffect, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import pako from 'pako'
import { useMarketStore } from '@/store/marketStore'
import { WS_URL } from '@/config'
import type { AssetSnapshot, MarketOverview, Timeframe, WsMessage } from '@/types/market'

const BASE_DELAY = 1_000
const MAX_DELAY  = 60_000

const RANGE_PHASES = new Set(['RANGE', 'ACCUMULATION_HINT', 'DISTRIBUTION_HINT'])

interface FullSnapshotPayload {
  snapshots: Partial<Record<string, AssetSnapshot[]>>
  overview:  MarketOverview | null
}

// pako substitui DecompressionStream (não disponível no React Native)
function decompressGzip(b64: string): FullSnapshotPayload {
  const binary = atob(b64)
  const bytes  = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
  const json = pako.ungzip(bytes, { to: 'string' })
  return JSON.parse(json) as FullSnapshotPayload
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
      const socket = new WebSocket(`${WS_URL}/ws/live`)
      ws.current = socket

      socket.onopen = () => {
        delay.current = BASE_DELAY
        setStatus('connected')
      }

      socket.onmessage = (ev) => {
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
            // Síncrono no RN (pako é síncrono) — sem await
            const payload = decompressGzip(msg.data)

            for (const [tf, assets] of Object.entries(payload.snapshots)) {
              if (!assets) continue

              qc.setQueryData(['assets', tf], assets)

              qc.setQueryData(
                ['forca-relativa', tf],
                assets
                  .filter((a) => a.force_vs_btc != null)
                  .sort((a, b) => (b.force_vs_btc ?? 0) - (a.force_vs_btc ?? 0)),
              )

              qc.setQueryData(
                ['gatilho', 'long', tf],
                assets
                  .filter((a) => (a.rsi_tf[tf as Timeframe] ?? 0) >= 60)
                  .sort((a, b) => (b.rsi_tf[tf as Timeframe] ?? 0) - (a.rsi_tf[tf as Timeframe] ?? 0))
                  .slice(0, 20),
              )

              qc.setQueryData(
                ['gatilho', 'short', tf],
                assets
                  .filter((a) => (a.rsi_tf[tf as Timeframe] ?? 100) <= 40)
                  .sort((a, b) => (a.rsi_tf[tf as Timeframe] ?? 100) - (b.rsi_tf[tf as Timeframe] ?? 100))
                  .slice(0, 20),
              )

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
