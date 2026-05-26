import { useState } from 'react'
import { ThumbsUp, ThumbsDown } from 'lucide-react'

type Rating = 'up' | 'down' | null

const KEY = 'painel_ratings'

function read(): Record<string, Rating> {
  try { return JSON.parse(localStorage.getItem(KEY) ?? '{}') } catch { return {} }
}

function write(symbol: string, v: Rating) {
  const m = read()
  if (v === null) delete m[symbol]
  else m[symbol] = v
  localStorage.setItem(KEY, JSON.stringify(m))
}

export function ThumbsRating({ symbol }: { symbol: string }) {
  const [rating, setRating] = useState<Rating>(() => read()[symbol] ?? null)

  const toggle = (v: Rating) => {
    const next = v === rating ? null : v
    write(symbol, next)
    setRating(next)
  }

  return (
    <div className="flex items-center gap-0.5">
      <button
        onClick={() => toggle('up')}
        className={`p-1 rounded transition-colors ${rating === 'up' ? 'text-bull' : 'text-muted hover:text-bull'}`}
      >
        <ThumbsUp size={11} />
      </button>
      <button
        onClick={() => toggle('down')}
        className={`p-1 rounded transition-colors ${rating === 'down' ? 'text-bear' : 'text-muted hover:text-bear'}`}
      >
        <ThumbsDown size={11} />
      </button>
    </div>
  )
}
