import { lazy, Suspense } from 'react'
import { Routes, Route } from 'react-router-dom'
import { Layout } from '@/components/layout/Layout'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import { Spinner } from '@/components/ui/Spinner'

const MapaTubaroes  = lazy(() => import('@/pages/MapaTubaroes'))
const GatilhoTatico = lazy(() => import('@/pages/GatilhoTatico'))
const TabelaAtivos  = lazy(() => import('@/pages/TabelaAtivos'))
const ForcaRelativa = lazy(() => import('@/pages/ForcaRelativa'))

function PageLoader() {
  return (
    <div className="flex justify-center py-20">
      <Spinner size="lg" />
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route element={<Layout />}>
          <Route
            index
            element={<Suspense fallback={<PageLoader />}><MapaTubaroes /></Suspense>}
          />
          <Route
            path="gatilho"
            element={<Suspense fallback={<PageLoader />}><GatilhoTatico /></Suspense>}
          />
          <Route
            path="ativos"
            element={<Suspense fallback={<PageLoader />}><TabelaAtivos /></Suspense>}
          />
          <Route
            path="forca-relativa"
            element={<Suspense fallback={<PageLoader />}><ForcaRelativa /></Suspense>}
          />
        </Route>
      </Routes>
    </ErrorBoundary>
  )
}
