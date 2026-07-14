import { Navigate, useNavigate } from 'react-router-dom'
import { useMe } from '../api/auth'
import { clearTokens } from '../api/client'

export default function Home() {
  const navigate = useNavigate()
  const { data: user, isLoading, isError } = useMe()

  function logout() {
    clearTokens()
    navigate('/login')
  }

  if (isLoading) return <main className="p-8 text-gray-500">Cargando…</main>
  if (isError || !user) {
    clearTokens()
    return <Navigate to="/login" replace />
  }

  return (
    <main className="min-h-screen bg-gray-50">
      <header className="flex items-center justify-between border-b border-gray-200 bg-white px-6 py-4">
        <h1 className="text-lg font-semibold text-gray-900">Finance</h1>
        <button
          type="button"
          onClick={logout}
          className="text-sm text-gray-600 hover:text-gray-900"
        >
          Cerrar sesión
        </button>
      </header>
      <section className="p-8">
        <h2 className="text-2xl font-semibold text-gray-900">Hola, {user.name} 👋</h2>
        <p className="mt-2 text-gray-600">
          Moneda base: {user.base_currency}. Los módulos de cuentas y transacciones llegan en la
          fase 2.
        </p>
      </section>
    </main>
  )
}
