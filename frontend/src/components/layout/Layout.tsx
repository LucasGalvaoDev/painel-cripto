import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { Header } from './Header'
import { useWebSocket } from '@/hooks/useWebSocket'

export function Layout() {
  useWebSocket()

  return (
    <div className="flex h-screen overflow-hidden bg-bg text-primary">
      <Sidebar />
      <div className="flex flex-col flex-1 min-w-0">
        <Header />
        <main className="flex-1 overflow-y-auto p-5">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
