import { useState } from 'react'

const KEY = 'painel_diary'

function read(): Record<string, string> {
  try { return JSON.parse(localStorage.getItem(KEY) ?? '{}') } catch { return {} }
}

function save(symbol: string, v: string) {
  const m = read()
  if (v) m[symbol] = v
  else delete m[symbol]
  localStorage.setItem(KEY, JSON.stringify(m))
}

export function DiaryField({ symbol }: { symbol: string }) {
  const [editing, setEditing]   = useState(false)
  const [saved, setSaved]       = useState(() => read()[symbol] ?? '')
  const [draft, setDraft]       = useState('')

  const startEdit = () => { setDraft(saved); setEditing(true) }

  const commit = () => {
    save(symbol, draft)
    setSaved(draft)
    setEditing(false)
  }

  const cancel = () => setEditing(false)

  if (editing) {
    return (
      <input
        autoFocus
        type="text"
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        className="text-xs bg-bg border border-border rounded px-1.5 py-0.5 w-28 focus:outline-none focus:border-teal/50"
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === 'Enter')  commit()
          if (e.key === 'Escape') cancel()
        }}
      />
    )
  }

  return (
    <span
      className="text-xs text-muted hover:text-secondary cursor-pointer truncate max-w-[100px] inline-block"
      title={saved || 'Adicionar nota'}
      onClick={() => setEditing(true)}
    >
      {saved || '+ nota'}
    </span>
  )
}
