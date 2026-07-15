import { useState } from 'react'
import {
  useBudgets,
  useCreateBudget,
  useDeleteBudget,
  useUpdateBudget,
  type Budget,
} from '../api/budgets'
import { useCategories } from '../api/categories'
import { useMe } from '../api/auth'
import { money } from '../format'

const inputClass =
  'rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none'
const currentMonth = () => new Date().toISOString().slice(0, 7)

function BudgetRow({
  budget,
  categoryName,
  currency,
}: {
  budget: Budget
  categoryName: string
  currency: string
}) {
  const updateBudget = useUpdateBudget()
  const deleteBudget = useDeleteBudget()
  const [editing, setEditing] = useState(false)
  const [amount, setAmount] = useState(budget.amount)

  const spent = Number(budget.spent)
  const limit = Number(budget.amount)
  const percent = limit > 0 ? Math.min(100, (spent / limit) * 100) : 0
  const over = spent > limit

  async function saveAmount(e: React.FormEvent) {
    e.preventDefault()
    await updateBudget.mutateAsync({ id: budget.id, amount })
    setEditing(false)
  }

  return (
    <li className="rounded-xl bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="font-medium text-gray-900">{categoryName}</p>
        <div className="flex gap-2 text-xs">
          <button
            type="button"
            onClick={() => setEditing((v) => !v)}
            className="text-blue-600 hover:underline"
          >
            {editing ? 'Cancelar' : 'Editar'}
          </button>
          <button
            type="button"
            onClick={() => deleteBudget.mutate(budget.id)}
            className="text-gray-400 hover:text-red-600"
          >
            Quitar
          </button>
        </div>
      </div>

      {editing ? (
        <form onSubmit={saveAmount} className="mt-2 flex gap-2">
          <input
            type="number"
            step="0.01"
            min="0.01"
            required
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            className={`w-40 ${inputClass}`}
          />
          <button
            type="submit"
            className="rounded-md bg-blue-600 px-3 text-sm font-medium text-white hover:bg-blue-700"
          >
            Guardar
          </button>
        </form>
      ) : (
        <p className="mt-2 text-sm text-gray-600">
          <span className={over ? 'font-medium text-red-600' : 'font-medium text-gray-900'}>
            {money(budget.spent, currency)}
          </span>{' '}
          de {money(budget.amount, currency)}
          {over && ' · excedido'}
        </p>
      )}
      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-100">
        <div
          className={`h-full rounded-full ${over ? 'bg-red-500' : 'bg-blue-600'}`}
          style={{ width: `${percent}%` }}
        />
      </div>
    </li>
  )
}

export default function Budgets() {
  const [month, setMonth] = useState(currentMonth())
  const { data: budgets = [], isLoading } = useBudgets(month)
  const { data: categories = [] } = useCategories()
  const { data: user } = useMe()
  const createBudget = useCreateBudget()
  const [form, setForm] = useState({ category_id: '', amount: '' })
  const [error, setError] = useState('')

  // ponytail: el presupuesto no guarda moneda; se muestra en la moneda base del usuario
  const currency = user?.base_currency ?? 'COP'
  const categoryName = (id: string) => categories.find((c) => c.id === id)?.name ?? '—'
  const available = categories.filter(
    (c) => c.kind === 'expense' && !budgets.some((b) => b.category_id === c.id)
  )

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await createBudget.mutateAsync(form)
      setForm({ category_id: '', amount: '' })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold text-gray-900">Presupuestos</h2>
        <label className="flex items-center gap-2 text-sm text-gray-600">
          Mes
          <input
            type="month"
            value={month}
            onChange={(e) => setMonth(e.target.value || currentMonth())}
            className={inputClass}
          />
        </label>
      </div>

      <form onSubmit={onSubmit} className="flex flex-wrap items-end gap-3 rounded-xl bg-white p-4 shadow-sm">
        <label className="block">
          <span className="mb-1 block text-sm text-gray-700">Categoría</span>
          <select
            required
            value={form.category_id}
            onChange={(e) => setForm({ ...form, category_id: e.target.value })}
            className={inputClass}
          >
            <option value="">Selecciona…</option>
            {available.map((category) => (
              <option key={category.id} value={category.id}>
                {category.parent_id ? `— ${category.name}` : category.name}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block text-sm text-gray-700">Tope mensual</span>
          <input
            type="number"
            step="0.01"
            min="0.01"
            required
            value={form.amount}
            onChange={(e) => setForm({ ...form, amount: e.target.value })}
            className={inputClass}
          />
        </label>
        <button
          type="submit"
          disabled={createBudget.isPending}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          Asignar
        </button>
        {error && (
          <p className="w-full text-sm text-red-600" role="alert">
            {error}
          </p>
        )}
      </form>

      {isLoading ? (
        <p className="text-gray-500">Cargando…</p>
      ) : (
        <>
          <ul className="grid gap-4 lg:grid-cols-2">
            {budgets.map((budget) => (
              <BudgetRow
                key={budget.id}
                budget={budget}
                categoryName={categoryName(budget.category_id)}
                currency={currency}
              />
            ))}
          </ul>
          {budgets.length === 0 && (
            <p className="text-gray-500">
              Sin presupuestos. Asigna un tope mensual a una categoría de gasto.
            </p>
          )}
        </>
      )}
    </div>
  )
}
