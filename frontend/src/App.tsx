import { Navigate, Route, Routes } from 'react-router-dom'
import { hasSession } from './api/client'
import Layout from './components/Layout'
import Accounts from './pages/Accounts'
import Budgets from './pages/Budgets'
import Categories from './pages/Categories'
import Dashboard from './pages/Dashboard'
import Goals from './pages/Goals'
import Loans from './pages/Loans'
import Login from './pages/Login'
import Register from './pages/Register'
import Transactions from './pages/Transactions'

function Protected({ children }: { children: React.ReactNode }) {
  if (!hasSession()) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="accounts" element={<Accounts />} />
        <Route path="transactions" element={<Transactions />} />
        <Route path="categories" element={<Categories />} />
        <Route path="loans" element={<Loans />} />
        <Route path="goals" element={<Goals />} />
        <Route path="budgets" element={<Budgets />} />
      </Route>
    </Routes>
  )
}
