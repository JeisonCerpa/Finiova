import { useState } from 'react'
import {
  useAccounts,
  useAdjustBalance,
  useCreateAccount,
  useDeleteAccount,
  useNetworth,
  useUpdateAccount,
  type Account,
  type AccountType,
} from '../api/accounts'
import { ACCOUNT_TYPE_LABELS, money } from '../format'

const emptyForm = {
  name: '',
  type: 'bank' as AccountType,
  currency: 'COP',
  initial_balance: '0',
  credit_limit: '',
}

export default function Accounts() {
  const { data: accounts = [], isLoading } = useAccounts()
  const { data: networth = [] } = useNetworth()
  const createAccount = useCreateAccount()
  const updateAccount = useUpdateAccount()
  const deleteAccount = useDeleteAccount()
  const adjustBalance = useAdjustBalance()
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState('')

  const active = accounts.filter((a) => !a.is_archived)
  const archived = accounts.filter((a) => a.is_archived)

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await createAccount.mutateAsync({
        name: form.name,
        type: form.type,
        currency: form.currency,
        initial_balance: form.initial_balance,
        credit_limit: form.type === 'credit_card' && form.credit_limit ? form.credit_limit : null,
      })
      setForm(emptyForm)
      setShowForm(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  async function onAdjust(account: Account) {
    // ponytail: prompt nativo en vez de un modal; suficiente para un solo campo
    const value = window.prompt(
      `Nuevo valor de "${account.name}" (actual: ${money(account.balance, account.currency)})`
    )
    if (!value) return
    try {
      await adjustBalance.mutateAsync({ id: account.id, new_balance: value.replace(',', '.') })
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  async function onDelete(id: string) {
    if (!window.confirm('¿Eliminar esta cuenta?')) return
    try {
      await deleteAccount.mutateAsync(id)
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  if (isLoading) return <p className="text-gray-500">Cargando…</p>

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold text-gray-900">Cuentas</h2>
        <button
          type="button"
          onClick={() => setShowForm((v) => !v)}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          {showForm ? 'Cancelar' : 'Nueva cuenta'}
        </button>
      </div>

      {networth.length > 0 && (
        <div className="flex flex-wrap gap-4">
          {networth.map((entry) => (
            <div key={entry.currency} className="rounded-xl bg-white px-5 py-3 shadow-sm">
              <p className="text-xs text-gray-500">Patrimonio {entry.currency}</p>
              <p
                className={`text-xl font-semibold ${
                  Number(entry.net) < 0 ? 'text-red-600' : 'text-gray-900'
                }`}
              >
                {money(entry.net, entry.currency)}
              </p>
              <p className="text-xs text-gray-500">
                Activos {money(entry.assets, entry.currency)} · Deudas{' '}
                {money(entry.debts, entry.currency)}
              </p>
            </div>
          ))}
        </div>
      )}

      {showForm && (
        <form onSubmit={onSubmit} className="grid gap-4 rounded-xl bg-white p-6 shadow sm:grid-cols-2">
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Nombre</span>
            <input
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Tipo</span>
            <select
              value={form.type}
              onChange={(e) => setForm({ ...form, type: e.target.value as AccountType })}
              className="w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
            >
              {Object.entries(ACCOUNT_TYPE_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Moneda</span>
            <input
              type="text"
              required
              minLength={3}
              maxLength={3}
              value={form.currency}
              onChange={(e) => setForm({ ...form, currency: e.target.value.toUpperCase() })}
              className="w-full rounded-md border border-gray-300 px-3 py-2 uppercase focus:border-blue-500 focus:outline-none"
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Saldo inicial</span>
            <input
              type="number"
              step="0.01"
              required
              value={form.initial_balance}
              onChange={(e) => setForm({ ...form, initial_balance: e.target.value })}
              className="w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
            />
          </label>
          {form.type === 'credit_card' && (
            <label className="block">
              <span className="mb-1 block text-sm text-gray-700">Cupo total</span>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={form.credit_limit}
                onChange={(e) => setForm({ ...form, credit_limit: e.target.value })}
                className="w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none"
              />
            </label>
          )}
          {error && (
            <p className="text-sm text-red-600 sm:col-span-2" role="alert">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={createAccount.isPending}
            className="rounded-md bg-blue-600 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50 sm:col-span-2"
          >
            Crear cuenta
          </button>
        </form>
      )}

      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {active.map((account) => (
          <li key={account.id} className="rounded-xl bg-white p-5 shadow-sm">
            <div className="flex items-start justify-between">
              <div>
                <p className="font-medium text-gray-900">{account.name}</p>
                <p className="text-xs text-gray-500">
                  {ACCOUNT_TYPE_LABELS[account.type]} · {account.currency}
                </p>
              </div>
              <div className="flex gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => onAdjust(account)}
                  className="text-blue-600 hover:underline"
                >
                  Actualizar valor
                </button>
                <button
                  type="button"
                  onClick={() => updateAccount.mutate({ id: account.id, is_archived: true })}
                  className="text-gray-400 hover:text-gray-700"
                >
                  Archivar
                </button>
                <button
                  type="button"
                  onClick={() => onDelete(account.id)}
                  className="text-gray-400 hover:text-red-600"
                >
                  Eliminar
                </button>
              </div>
            </div>
            <p
              className={`mt-3 text-2xl font-semibold ${
                Number(account.balance) < 0 ? 'text-red-600' : 'text-gray-900'
              }`}
            >
              {money(account.balance, account.currency)}
            </p>
            {account.type === 'credit_card' && account.credit_limit && (
              <p className="mt-1 text-xs text-gray-500">
                Disponible{' '}
                {money(Number(account.credit_limit) + Number(account.balance), account.currency)}{' '}
                de {money(account.credit_limit, account.currency)} de cupo
              </p>
            )}
          </li>
        ))}
      </ul>
      {active.length === 0 && !showForm && (
        <p className="text-gray-500">No tienes cuentas todavía. Crea la primera.</p>
      )}

      {archived.length > 0 && (
        <details className="text-sm text-gray-600">
          <summary className="cursor-pointer">Archivadas ({archived.length})</summary>
          <ul className="mt-2 space-y-1">
            {archived.map((account) => (
              <li key={account.id} className="flex items-center gap-3">
                <span>
                  {account.name} — {money(account.balance, account.currency)}
                </span>
                <button
                  type="button"
                  onClick={() => updateAccount.mutate({ id: account.id, is_archived: false })}
                  className="text-blue-600 hover:underline"
                >
                  Restaurar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}
