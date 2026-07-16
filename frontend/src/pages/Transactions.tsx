import { useMemo, useState } from 'react'
import { useAccounts } from '../api/accounts'
import { useCategories } from '../api/categories'
import {
  useCreateTransaction,
  useDeleteTransaction,
  useTransactions,
  type TransactionKind,
} from '../api/transactions'
import { downloadFile } from '../api/client'
import { money } from '../format'

const PAGE_SIZE = 20
const KIND_LABELS: Record<TransactionKind, string> = {
  income: 'Ingreso',
  expense: 'Gasto',
  transfer: 'Transferencia',
}

const today = () => new Date().toISOString().slice(0, 10)

const emptyForm = {
  kind: 'expense' as TransactionKind,
  account_id: '',
  amount: '',
  category_id: '',
  transfer_account_id: '',
  transfer_amount: '',
  date: today(),
  description: '',
}

export default function Transactions() {
  const { data: accounts = [] } = useAccounts()
  const { data: categories = [] } = useCategories()
  const createTransaction = useCreateTransaction()
  const deleteTransaction = useDeleteTransaction()

  const [filters, setFilters] = useState({ account_id: '', kind: '', from: '', to: '' })
  const [page, setPage] = useState(1)
  const { data, isLoading } = useTransactions({
    account_id: filters.account_id || undefined,
    kind: (filters.kind || undefined) as TransactionKind | undefined,
    from: filters.from || undefined,
    to: filters.to || undefined,
    page,
    size: PAGE_SIZE,
  })

  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState('')

  const accountById = useMemo(() => new Map(accounts.map((a) => [a.id, a])), [accounts])
  const categoryById = useMemo(() => new Map(categories.map((c) => [c.id, c])), [categories])

  const activeAccounts = accounts.filter((a) => !a.is_archived)
  const formCategories = categories.filter((c) => c.kind === form.kind)
  const origin = accountById.get(form.account_id)
  const destination = accountById.get(form.transfer_account_id)
  const needsTransferAmount =
    form.kind === 'transfer' && origin && destination && origin.currency !== destination.currency

  function setFilter(patch: Partial<typeof filters>) {
    setFilters({ ...filters, ...patch })
    setPage(1)
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await createTransaction.mutateAsync({
        account_id: form.account_id,
        kind: form.kind,
        amount: form.amount,
        date: form.date,
        description: form.description,
        category_id: form.kind !== 'transfer' && form.category_id ? form.category_id : null,
        transfer_account_id: form.kind === 'transfer' ? form.transfer_account_id : null,
        transfer_amount: needsTransferAmount ? form.transfer_amount : null,
      })
      setForm({ ...emptyForm, kind: form.kind, account_id: form.account_id, date: form.date })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  async function onExport() {
    const params = new URLSearchParams()
    for (const [key, value] of Object.entries(filters)) {
      if (value) params.set(key, value)
    }
    try {
      await downloadFile(`/transactions/export?${params}`, 'transacciones.csv')
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  async function onDelete(id: string) {
    if (!window.confirm('¿Eliminar esta transacción?')) return
    try {
      await deleteTransaction.mutateAsync(id)
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1
  const inputClass =
    'rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none'

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold text-gray-900">Transacciones</h2>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={onExport}
            className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
          >
            Exportar CSV
          </button>
          <button
            type="button"
            onClick={() => setShowForm((v) => !v)}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            {showForm ? 'Cancelar' : 'Nueva transacción'}
          </button>
        </div>
      </div>

      {showForm && (
        <form onSubmit={onSubmit} className="grid gap-4 rounded-xl bg-white p-6 shadow sm:grid-cols-2">
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Tipo</span>
            <select
              value={form.kind}
              onChange={(e) =>
                setForm({
                  ...form,
                  kind: e.target.value as TransactionKind,
                  category_id: '',
                  transfer_account_id: '',
                  transfer_amount: '',
                })
              }
              className={`w-full ${inputClass}`}
            >
              <option value="expense">Gasto</option>
              <option value="income">Ingreso</option>
              <option value="transfer">Transferencia</option>
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">
              {form.kind === 'transfer' ? 'Cuenta origen' : 'Cuenta'}
            </span>
            <select
              required
              value={form.account_id}
              onChange={(e) => setForm({ ...form, account_id: e.target.value })}
              className={`w-full ${inputClass}`}
            >
              <option value="">Selecciona…</option>
              {activeAccounts.map((account) => (
                <option key={account.id} value={account.id}>
                  {account.name} ({account.currency})
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">
              Monto{origin ? ` (${origin.currency})` : ''}
            </span>
            <input
              type="number"
              step="0.01"
              min="0.01"
              required
              value={form.amount}
              onChange={(e) => setForm({ ...form, amount: e.target.value })}
              className={`w-full ${inputClass}`}
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Fecha</span>
            <input
              type="date"
              required
              value={form.date}
              onChange={(e) => setForm({ ...form, date: e.target.value })}
              className={`w-full ${inputClass}`}
            />
          </label>

          {form.kind !== 'transfer' && (
            <label className="block">
              <span className="mb-1 block text-sm text-gray-700">Categoría</span>
              <select
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                className={`w-full ${inputClass}`}
              >
                <option value="">Sin categoría</option>
                {formCategories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.parent_id ? `— ${category.name}` : category.name}
                  </option>
                ))}
              </select>
            </label>
          )}

          {form.kind === 'transfer' && (
            <label className="block">
              <span className="mb-1 block text-sm text-gray-700">Cuenta destino</span>
              <select
                required
                value={form.transfer_account_id}
                onChange={(e) => setForm({ ...form, transfer_account_id: e.target.value })}
                className={`w-full ${inputClass}`}
              >
                <option value="">Selecciona…</option>
                {activeAccounts
                  .filter((a) => a.id !== form.account_id)
                  .map((account) => (
                    <option key={account.id} value={account.id}>
                      {account.name} ({account.currency})
                    </option>
                  ))}
              </select>
            </label>
          )}

          {needsTransferAmount && (
            <label className="block">
              <span className="mb-1 block text-sm text-gray-700">
                Monto recibido ({destination.currency})
              </span>
              <input
                type="number"
                step="0.01"
                min="0.01"
                required
                value={form.transfer_amount}
                onChange={(e) => setForm({ ...form, transfer_amount: e.target.value })}
                className={`w-full ${inputClass}`}
              />
            </label>
          )}

          <label className="block sm:col-span-2">
            <span className="mb-1 block text-sm text-gray-700">Descripción (opcional)</span>
            <input
              type="text"
              maxLength={255}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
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
            disabled={createTransaction.isPending}
            className="rounded-md bg-blue-600 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50 sm:col-span-2"
          >
            Guardar
          </button>
        </form>
      )}

      <div className="flex flex-wrap items-end gap-3 rounded-xl bg-white p-4 shadow-sm">
        <label className="block">
          <span className="mb-1 block text-xs text-gray-500">Cuenta</span>
          <select
            value={filters.account_id}
            onChange={(e) => setFilter({ account_id: e.target.value })}
            className={inputClass}
          >
            <option value="">Todas</option>
            {accounts.map((account) => (
              <option key={account.id} value={account.id}>
                {account.name}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block text-xs text-gray-500">Tipo</span>
          <select
            value={filters.kind}
            onChange={(e) => setFilter({ kind: e.target.value })}
            className={inputClass}
          >
            <option value="">Todos</option>
            <option value="expense">Gastos</option>
            <option value="income">Ingresos</option>
            <option value="transfer">Transferencias</option>
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block text-xs text-gray-500">Desde</span>
          <input
            type="date"
            value={filters.from}
            onChange={(e) => setFilter({ from: e.target.value })}
            className={inputClass}
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs text-gray-500">Hasta</span>
          <input
            type="date"
            value={filters.to}
            onChange={(e) => setFilter({ to: e.target.value })}
            className={inputClass}
          />
        </label>
      </div>

      <div className="overflow-x-auto rounded-xl bg-white shadow-sm">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-xs text-gray-500">
              <th className="px-4 py-3 font-medium">Fecha</th>
              <th className="px-4 py-3 font-medium">Descripción</th>
              <th className="px-4 py-3 font-medium">Cuenta</th>
              <th className="px-4 py-3 font-medium">Categoría</th>
              <th className="px-4 py-3 text-right font-medium">Monto</th>
              <th className="px-4 py-3"></th>
            </tr>
          </thead>
          <tbody>
            {(data?.items ?? []).map((tx) => {
              const account = accountById.get(tx.account_id)
              const destinationAccount = tx.transfer_account_id
                ? accountById.get(tx.transfer_account_id)
                : null
              return (
                <tr key={tx.id} className="group border-b border-gray-100 last:border-0">
                  <td className="whitespace-nowrap px-4 py-3 text-gray-600">{tx.date}</td>
                  <td className="px-4 py-3 text-gray-900">
                    {tx.description || KIND_LABELS[tx.kind]}
                  </td>
                  <td className="px-4 py-3 text-gray-600">
                    {account?.name ?? '—'}
                    {destinationAccount ? ` → ${destinationAccount.name}` : ''}
                  </td>
                  <td className="px-4 py-3 text-gray-600">
                    {tx.category_id ? (categoryById.get(tx.category_id)?.name ?? '—') : '—'}
                  </td>
                  <td
                    className={`whitespace-nowrap px-4 py-3 text-right font-medium ${
                      tx.kind === 'income'
                        ? 'text-green-600'
                        : tx.kind === 'expense'
                          ? 'text-red-600'
                          : 'text-gray-900'
                    }`}
                  >
                    {tx.kind === 'expense' ? '−' : tx.kind === 'income' ? '+' : ''}
                    {money(tx.amount, tx.currency)}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => onDelete(tx.id)}
                      className="invisible text-xs text-gray-400 hover:text-red-600 group-hover:visible"
                    >
                      Eliminar
                    </button>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        {isLoading && <p className="p-4 text-gray-500">Cargando…</p>}
        {!isLoading && data?.total === 0 && (
          <p className="p-4 text-gray-500">No hay transacciones con estos filtros.</p>
        )}
      </div>

      {data && data.total > PAGE_SIZE && (
        <div className="flex items-center justify-between text-sm text-gray-600">
          <span>
            {data.total} transacciones · página {page} de {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage(page - 1)}
              className="rounded-md border border-gray-300 px-3 py-1 hover:bg-gray-100 disabled:opacity-40"
            >
              Anterior
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage(page + 1)}
              className="rounded-md border border-gray-300 px-3 py-1 hover:bg-gray-100 disabled:opacity-40"
            >
              Siguiente
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
