import { Navigate, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useMe } from '../api/auth'
import { clearTokens } from '../api/client'

const links = [
  { to: '/', label: 'Resumen' },
  { to: '/accounts', label: 'Cuentas' },
  { to: '/transactions', label: 'Transacciones' },
  { to: '/categories', label: 'Categorías' },
  { to: '/loans', label: 'Préstamos' },
  { to: '/goals', label: 'Metas' },
  { to: '/budgets', label: 'Presupuestos' },
]

export default function Layout() {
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
    <div className="min-h-screen bg-gray-50">
      <header className="flex items-center justify-between border-b border-gray-200 bg-white px-6 py-3">
        <div className="flex items-center gap-6">
          <h1 className="text-lg font-semibold text-gray-900">Finance</h1>
          <nav className="flex gap-1">
            {links.map(({ to, label }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `rounded-md px-3 py-1.5 text-sm ${
                    isActive
                      ? 'bg-blue-50 font-medium text-blue-700'
                      : 'text-gray-600 hover:bg-gray-100'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-sm text-gray-600">{user.name}</span>
          <button
            type="button"
            onClick={logout}
            className="text-sm text-gray-600 hover:text-gray-900"
          >
            Cerrar sesión
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-5xl p-6">
        <Outlet />
      </main>
    </div>
  )
}
