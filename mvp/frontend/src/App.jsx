import { useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import ProtectedRoute from './components/ProtectedRoute'
import { apiFetch } from './api/client'
import { useAuth } from './store/auth'
import { useCart } from './store/cart'
import Cart from './pages/Cart'
import Home from './pages/Home'
import Login from './pages/Login'
import Orders from './pages/Orders'
import ProducerDashboard from './pages/ProducerDashboard'
import Register from './pages/Register'

function ColdStartBanner({ visible }) {
  if (!visible) return null
  return (
    <div className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-center text-sm text-amber-900">
      ⏳ Réveil du serveur en cours… L'hébergement gratuit peut mettre jusqu'à 30 secondes à
      répondre lors de la première requête.
    </div>
  )
}

function Layout() {
  const token = useAuth((state) => state.token)
  const user = useAuth((state) => state.user)
  const refreshCart = useCart((state) => state.refresh)
  const [warming, setWarming] = useState(false)

  useEffect(() => {
    let active = true
    const timer = setTimeout(() => {
      if (active) setWarming(true)
    }, 2500)
    apiFetch('/health')
      .catch(() => {})
      .finally(() => {
        clearTimeout(timer)
        if (active) setWarming(false)
      })
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [])

  useEffect(() => {
    if (token && user?.role === 'client') {
      refreshCart()
    } else {
      useCart.getState().clearLocal()
    }
  }, [token, user, refreshCart])

  return (
    <div className="flex min-h-screen flex-col">
      <ColdStartBanner visible={warming} />
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/panier"
            element={
              <ProtectedRoute role="client">
                <Cart />
              </ProtectedRoute>
            }
          />
          <Route
            path="/commandes"
            element={
              <ProtectedRoute role="client">
                <Orders />
              </ProtectedRoute>
            }
          />
          <Route
            path="/producteur"
            element={
              <ProtectedRoute role="producteur">
                <ProducerDashboard />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <footer className="border-t border-slate-200 bg-white/70">
        <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 py-5 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
          <p>
            <strong className="text-slate-700">PanierLocal</strong> — circuit court & commandes
            groupées multi-producteurs.
          </p>
          <p>Projet 9 · DZ-Fellah Lite · MVP</p>
        </div>
      </footer>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Layout />
    </BrowserRouter>
  )
}
