import { useEffect, useState } from 'react'
import { Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { checkHealth } from './api/client'
import Navbar from './components/Navbar'
import ProtectedRoute from './components/ProtectedRoute'
import Toast from './components/Toast'
import Cart from './pages/Cart'
import Home from './pages/Home'
import Login from './pages/Login'
import NotFound from './pages/NotFound'
import Orders from './pages/Orders'
import ProducerDashboard from './pages/ProducerDashboard'
import Register from './pages/Register'
import { useAuthStore } from './store/auth'

function Layout() {
  const { pathname } = useLocation()

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-stone-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 py-5 text-xs text-stone-500 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>PanierLocal — le circuit court des producteurs locaux algériens.</p>
          <p>Projet GL 2026 · DZ-Fellah Lite · v0.1</p>
        </div>
      </footer>
    </div>
  )
}

export default function App() {
  const [slowStart, setSlowStart] = useState(false)
  const token = useAuthStore((state) => state.token)
  const refreshMe = useAuthStore((state) => state.refreshMe)

  // Cold-start detection: call /health on load and warn if the first answer takes > 2.5 s.
  useEffect(() => {
    let cancelled = false
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      if (!cancelled) setSlowStart(true)
    }, 2500)

    checkHealth(controller.signal)
      .catch(() => {})
      .finally(() => {
        window.clearTimeout(timer)
        if (!cancelled) setSlowStart(false)
      })

    return () => {
      cancelled = true
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [])

  // Revalidate a persisted session in the background; invalid tokens are cleared.
  useEffect(() => {
    if (!token) return
    refreshMe().catch(() => {})
  }, [token, refreshMe])

  return (
    <>
      {slowStart && (
        <div className="fixed inset-x-0 top-0 z-50 px-3 pt-3" role="status" aria-live="polite">
          <div className="mx-auto flex max-w-2xl items-center gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900 shadow-lg">
            <span
              className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-amber-700 border-t-transparent"
              aria-hidden="true"
            />
            <p>
              <span className="font-semibold">Le serveur démarre…</span> Le premier chargement peut
              prendre jusqu&apos;à 30 secondes.
            </p>
          </div>
        </div>
      )}

      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="/panier" element={<Cart />} />
          <Route
            path="/commandes"
            element={
              <ProtectedRoute allowedRoles={['client', 'producteur']}>
                <Orders />
              </ProtectedRoute>
            }
          />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/producteur"
            element={
              <ProtectedRoute allowedRoles={['producteur']}>
                <ProducerDashboard />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
      <Toast />
    </>
  )
}
