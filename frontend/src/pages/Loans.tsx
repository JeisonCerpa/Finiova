import { useState } from 'react'
import { useAccounts } from '../api/accounts'
import {
  useCreateLoan,
  useCreatePayment,
  useDeleteLoan,
  useLoans,
  useUpdateLoan,
  type Loan,
  type LoanKind,
} from '../api/loans'
import { money } from '../format'

const today = () => new Date().toISOString().slice(0, 10)
const emptyForm = {
  name: '',
  kind: 'borrowed' as LoanKind,
  principal: '',
  currency: 'COP',
  description: '',
}

const inputClass =
  'rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none'

function PaymentForm({ loan, onDone }: { loan: Loan; onDone: () => void }) {
  const { data: accounts = [] } = useAccounts()
  const createPayment = useCreatePayment()
  const [form, setForm] = useState({
    account_id: '',
    amount: '',
    interest_amount: '',
    date: today(),
  })
  const [error, setError] = useState('')
  const options = accounts.filter((a) => !a.is_archived && a.currency === loan.currency)

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await createPayment.mutateAsync({
        loanId: loan.id,
        account_id: form.account_id,
        amount: form.amount,
        interest_amount: form.interest_amount || null,
        date: form.date,
      })
      onDone()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  return (
    <form onSubmit={onSubmit} className="mt-4 grid gap-3 border-t border-gray-100 pt-4 sm:grid-cols-2">
      <label className="block">
        <span className="mb-1 block text-sm text-gray-700">
          {loan.kind === 'borrowed' ? 'Pagar desde' : 'Recibir en'}
        </span>
        <select
          required
          value={form.account_id}
          onChange={(e) => setForm({ ...form, account_id: e.target.value })}
          className={`w-full ${inputClass}`}
        >
          <option value="">Selecciona cuenta…</option>
          {options.map((account) => (
            <option key={account.id} value={account.id}>
              {account.name}
            </option>
          ))}
        </select>
      </label>
      <label className="block">
        <span className="mb-1 block text-sm text-gray-700">Monto del pago</span>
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
        <span className="mb-1 block text-sm text-gray-700">De esto, interés (opcional)</span>
        <input
          type="number"
          step="0.01"
          min="0"
          value={form.interest_amount}
          onChange={(e) => setForm({ ...form, interest_amount: e.target.value })}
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
      {error && (
        <p className="text-sm text-red-600 sm:col-span-2" role="alert">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={createPayment.isPending}
        className="rounded-md bg-blue-600 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 sm:col-span-2"
      >
        Registrar pago
      </button>
    </form>
  )
}

function LoanCard({ loan }: { loan: Loan }) {
  const updateLoan = useUpdateLoan()
  const deleteLoan = useDeleteLoan()
  const [paying, setPaying] = useState(false)

  const principal = Number(loan.principal)
  const paid = Number(loan.paid_capital)
  const percent = principal > 0 ? Math.min(100, Math.max(0, (paid / principal) * 100)) : 0

  async function onDelete() {
    if (!window.confirm('¿Eliminar este préstamo?')) return
    try {
      await deleteLoan.mutateAsync(loan.id)
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  return (
    <li className={`rounded-xl bg-white p-5 shadow-sm ${loan.is_closed ? 'opacity-60' : ''}`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="font-medium text-gray-900">{loan.name}</p>
          <p className="text-xs text-gray-500">
            {loan.kind === 'borrowed' ? 'Yo debo' : 'Me deben'} · {loan.currency}
            {loan.is_closed ? ' · Saldado' : ''}
          </p>
        </div>
        <div className="flex gap-2 text-xs">
          {!loan.is_closed && (
            <>
              <button
                type="button"
                onClick={() => setPaying((v) => !v)}
                className="text-blue-600 hover:underline"
              >
                {paying ? 'Cancelar' : 'Registrar pago'}
              </button>
              <button
                type="button"
                onClick={() => updateLoan.mutate({ id: loan.id, is_closed: true })}
                className="text-gray-400 hover:text-gray-700"
              >
                Marcar saldado
              </button>
            </>
          )}
          {loan.is_closed && (
            <button
              type="button"
              onClick={() => updateLoan.mutate({ id: loan.id, is_closed: false })}
              className="text-gray-400 hover:text-gray-700"
            >
              Reabrir
            </button>
          )}
          <button type="button" onClick={onDelete} className="text-gray-400 hover:text-red-600">
            Eliminar
          </button>
        </div>
      </div>

      <p className="mt-3 text-2xl font-semibold text-gray-900">
        {money(loan.pending, loan.currency)}
        <span className="ml-2 text-sm font-normal text-gray-500">
          pendiente de {money(loan.principal, loan.currency)}
        </span>
      </p>
      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-100">
        <div className="h-full rounded-full bg-blue-600" style={{ width: `${percent}%` }} />
      </div>
      <p className="mt-1 text-xs text-gray-500">
        {percent.toFixed(0)}% pagado ({money(loan.paid_capital, loan.currency)} de capital)
      </p>

      {paying && <PaymentForm loan={loan} onDone={() => setPaying(false)} />}
    </li>
  )
}

export default function Loans() {
  const { data: loans = [], isLoading } = useLoans()
  const createLoan = useCreateLoan()
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState('')

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await createLoan.mutateAsync(form)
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
        <h2 className="text-2xl font-semibold text-gray-900">Préstamos</h2>
        <button
          type="button"
          onClick={() => setShowForm((v) => !v)}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          {showForm ? 'Cancelar' : 'Nuevo préstamo'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={onSubmit} className="grid gap-4 rounded-xl bg-white p-6 shadow sm:grid-cols-2">
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Nombre</span>
            <input
              type="text"
              required
              placeholder="Crédito del banco, le presté a Juan…"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className={`w-full ${inputClass}`}
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Dirección</span>
            <select
              value={form.kind}
              onChange={(e) => setForm({ ...form, kind: e.target.value as LoanKind })}
              className={`w-full ${inputClass}`}
            >
              <option value="borrowed">Yo debo</option>
              <option value="lent">Me deben</option>
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm text-gray-700">Monto</span>
            <input
              type="number"
              step="0.01"
              min="0.01"
              required
              value={form.principal}
              onChange={(e) => setForm({ ...form, principal: e.target.value })}
              className={`w-full ${inputClass}`}
            />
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
              className={`w-full uppercase ${inputClass}`}
            />
          </label>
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
            disabled={createLoan.isPending}
            className="rounded-md bg-blue-600 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50 sm:col-span-2"
          >
            Crear préstamo
          </button>
        </form>
      )}

      <ul className="grid gap-4 lg:grid-cols-2">
        {loans.map((loan) => (
          <LoanCard key={loan.id} loan={loan} />
        ))}
      </ul>
      {loans.length === 0 && !showForm && (
        <p className="text-gray-500">No tienes préstamos registrados.</p>
      )}
    </div>
  )
}
