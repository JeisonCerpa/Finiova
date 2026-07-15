import { useState } from 'react'
import { useAccounts } from '../api/accounts'
import { useCreateGoal, useDeleteGoal, useGoals, type Goal } from '../api/goals'
import { money } from '../format'

const inputClass =
  'rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none'
const emptyForm = { name: '', account_id: '', target_amount: '', target_date: '' }

function GoalCard({ goal, accountName }: { goal: Goal; accountName: string }) {
  const deleteGoal = useDeleteGoal()
  const current = Number(goal.current_amount)
  const target = Number(goal.target_amount)
  const percent = target > 0 ? Math.min(100, Math.max(0, (current / target) * 100)) : 0
  const achieved = current >= target

  async function onDelete() {
    if (!window.confirm('¿Eliminar esta meta?')) return
    try {
      await deleteGoal.mutateAsync(goal.id)
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  return (
    <li className="rounded-xl bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between">
        <div>
          <p className="font-medium text-gray-900">
            {goal.name} {achieved && '🎉'}
          </p>
          <p className="text-xs text-gray-500">
            Cuenta: {accountName}
            {goal.target_date ? ` · Fecha objetivo: ${goal.target_date}` : ''}
          </p>
        </div>
        <button
          type="button"
          onClick={onDelete}
          className="text-xs text-gray-400 hover:text-red-600"
        >
          Eliminar
        </button>
      </div>
      <p className="mt-3 text-2xl font-semibold text-gray-900">
        {money(goal.current_amount, goal.currency)}
        <span className="ml-2 text-sm font-normal text-gray-500">
          de {money(goal.target_amount, goal.currency)}
        </span>
      </p>
      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-100">
        <div
          className={`h-full rounded-full ${achieved ? 'bg-green-500' : 'bg-blue-600'}`}
          style={{ width: `${percent}%` }}
        />
      </div>
      <p className="mt-1 text-xs text-gray-500">{percent.toFixed(0)}% alcanzado</p>
    </li>
  )
}

export default function Goals() {
  const { data: goals = [], isLoading } = useGoals()
  const { data: accounts = [] } = useAccounts()
  const createGoal = useCreateGoal()
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState('')

  const accountName = (id: string) => accounts.find((a) => a.id === id)?.name ?? '—'

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await createGoal.mutateAsync({
        name: form.name,
        account_id: form.account_id,
        target_amount: form.target_amount,
        target_date: form.target_date || null,
      })
      setForm(emptyForm)
      setShowForm(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  if (isLoading) return <p className="text-gray-500">Cargando…</p>

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold text-gray-900">Metas de ahorro</h2>
        <button
          type="button"
          onClick={() => setShowForm((v) => !v)}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          {showForm ? 'Cancelar' : 'Nueva meta'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={onSubmit} className="grid gap-4 rounded-xl bg-white p-6 shadow sm:grid-cols-2">
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Nombre</span>
            <input
              type="text"
              required
              placeholder="Viaje, fondo de emergencia…"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className={`w-full ${inputClass}`}
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Cuenta vinculada</span>
            <select
              required
              value={form.account_id}
              onChange={(e) => setForm({ ...form, account_id: e.target.value })}
              className={`w-full ${inputClass}`}
            >
              <option value="">Selecciona…</option>
              {accounts
                .filter((a) => !a.is_archived)
                .map((account) => (
                  <option key={account.id} value={account.id}>
                    {account.name} ({account.currency})
                  </option>
                ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Monto objetivo</span>
            <input
              type="number"
              step="0.01"
              min="0.01"
              required
              value={form.target_amount}
              onChange={(e) => setForm({ ...form, target_amount: e.target.value })}
              className={`w-full ${inputClass}`}
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Fecha objetivo (opcional)</span>
            <input
              type="date"
              value={form.target_date}
              onChange={(e) => setForm({ ...form, target_date: e.target.value })}
              className={`w-full ${inputClass}`}
            />
          </label>
          {error && (
            <p className="text-sm text-red-600 sm:col-span-2" role="alert">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={createGoal.isPending}
            className="rounded-md bg-blue-600 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50 sm:col-span-2"
          >
            Crear meta
          </button>
        </form>
      )}

      <ul className="grid gap-4 lg:grid-cols-2">
        {goals.map((goal) => (
          <GoalCard key={goal.id} goal={goal} accountName={accountName(goal.account_id)} />
        ))}
      </ul>
      {goals.length === 0 && !showForm && (
        <p className="text-gray-500">
          No tienes metas. Crea una cuenta de ahorros y vincúlale una meta.
        </p>
      )}
    </div>
  )
}
