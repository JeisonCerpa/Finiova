import { Navigate, Route, Routes } from 'react-router-dom'
import { hasSession } from './api/client'
import Home from './pages/Home'
import Login from './pages/Login'
import Register from './pages/Register'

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
            <Home />
          </Protected>
        }
      />
    </Routes>
  )
}
