import { NavLink } from 'react-router-dom'
import { Activity, Zap, LayoutGrid, TrendingUp } from 'lucide-react'

const nav = [
  { to: '/',               icon: Activity,    label: 'Mapa dos Tubarões' },
  { to: '/gatilho',        icon: Zap,         label: 'Gatilho Tático'    },
  { to: '/ativos',         icon: LayoutGrid,  label: 'Tabela de Ativos'  },
  { to: '/forca-relativa', icon: TrendingUp,  label: 'Força Relativa'    },
]

export function Sidebar() {
  return (
    <aside className="w-56 shrink-0 bg-surface border-r border-border flex flex-col py-4">
      <div className="px-5 mb-6">
        <span className="text-teal font-bold text-lg tracking-tight">Painel 2.0</span>
      </div>
      <nav className="flex flex-col gap-1 px-2">
        {nav.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors ${
                isActive
                  ? 'bg-teal/10 text-teal'
                  : 'text-secondary hover:bg-white/5 hover:text-primary'
              }`
            }
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
