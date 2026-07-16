import { useMemo } from 'react'
import { useNetworth } from '../api/accounts'
import { useByCategory, useMonthly, useRates } from '../api/analytics'
import { downloadFile } from '../api/client'
import { money } from '../format'

const currentMonth = () => new Date().toISOString().slice(0, 7)

function monthLabel(ym: string) {
  const [year, month] = ym.split('-').map(Number)
  return new Date(year, month - 1, 1).toLocaleDateString('es-CO', { month: 'short' })
}

function monthRange(ym: string) {
  const [year, month] = ym.split('-').map(Number)
  const lastDay = new Date(year, month, 0).getDate()
  return { from: `${ym}-01`, to: `${ym}-${String(lastDay).padStart(2, '0')}` }
}

function Delta({
  current,
  previous,
  higherIsWorse = false,
}: {
  current: number
  previous: number
  higherIsWorse?: boolean
}) {
  if (previous === 0) return <p className="text-xs text-gray-400">— vs mes anterior</p>
  const pct = ((current - previous) / previous) * 100
  const good = higherIsWorse ? pct <= 0 : pct >= 0
  return (
    <p className={`text-xs ${good ? 'text-green-600' : 'text-red-600'}`}>
      {pct >= 0 ? '▲' : '▼'} {Math.abs(pct).toFixed(0)}% vs mes anterior
    </p>
  )
}

export default function Dashboard() {
  const month = currentMonth()
  const { data: monthly, isLoading } = useMonthly(12)
  const range = monthRange(month)
  const { data: byCategory } = useByCategory(range.from, range.to)
  const { data: networth = [] } = useNetworth()
  const { data: ratesData } = useRates()

  const months = monthly?.months ?? []
  const currency = monthly?.currency ?? 'COP'
  const current = months.at(-1)
  const previous = months.at(-2)
  const income = Number(current?.income ?? 0)
  const expense = Number(current?.expense ?? 0)
  const prevIncome = Number(previous?.income ?? 0)
  const prevExpense = Number(previous?.expense ?? 0)
  const net = income - expense
  const prevNet = prevIncome - prevExpense
  const savingsRate = income > 0 ? (net / income) * 100 : null
  const prevSavingsRate = prevIncome > 0 ? ((prevIncome - prevExpense) / prevIncome) * 100 : null

  const chartMax = Math.max(1, ...months.flatMap((p) => [Number(p.income), Number(p.expense)]))
  const topCategories = (byCategory?.items ?? []).slice(0, 6)
  const topMax = Math.max(1, ...topCategories.map((c) => Number(c.total)))

  const patrimony = useMemo(() => {
    if (!ratesData) return null
    const { base, rates } = ratesData
    let total = 0
    const missing: string[] = []
    for (const entry of networth) {
      if (entry.currency === base) {
        total += Number(entry.net)
        continue
      }
      const from = Number(rates[entry.currency])
      const to = Number(rates[base])
      if (!from || !to) {
        missing.push(entry.currency)
        continue
      }
      total += (Number(entry.net) / from) * to
    }
    return { total, missing, base }
  }, [networth, ratesData])

  async function onDownloadReport() {
    try {
      await downloadFile(`/analytics/report?month=${month}`, `reporte-${month}.pdf`)
    } catch (err) {
      window.alert(err instanceof Error ? err.message : 'Error inesperado')
    }
  }

  if (isLoading) return <p className="text-gray-500">Cargando…</p>

  const missingRates = monthly?.missing_rates ?? []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold text-gray-900">Resumen</h2>
        <button
          type="button"
          onClick={onDownloadReport}
          className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
        >
          Descargar reporte PDF
        </button>
      </div>

      {missingRates.length > 0 && (
        <p className="rounded-md bg-amber-50 px-4 py-2 text-sm text-amber-800">
          Sin tasa de cambio para {missingRates.join(', ')}: esos montos no se incluyen en los
          totales.
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl bg-white p-5 shadow-sm">
          <p className="text-xs text-gray-500">Ingresos del mes</p>
          <p className="text-xl font-semibold text-green-600">{money(income, currency)}</p>
          <Delta current={income} previous={prevIncome} />
        </div>
        <div className="rounded-xl bg-white p-5 shadow-sm">
          <p className="text-xs text-gray-500">Gastos del mes</p>
          <p className="text-xl font-semibold text-red-600">{money(expense, currency)}</p>
          <Delta current={expense} previous={prevExpense} higherIsWorse />
        </div>
        <div className="rounded-xl bg-white p-5 shadow-sm">
          <p className="text-xs text-gray-500">Ahorro del mes</p>
          <p className={`text-xl font-semibold ${net < 0 ? 'text-red-600' : 'text-gray-900'}`}>
            {money(net, currency)}
          </p>
          <Delta current={net} previous={prevNet} />
        </div>
        <div className="rounded-xl bg-white p-5 shadow-sm">
          <p className="text-xs text-gray-500">Tasa de ahorro</p>
          <p className="text-xl font-semibold text-gray-900">
            {savingsRate === null ? '—' : `${savingsRate.toFixed(0)}%`}
          </p>
          <p className="text-xs text-gray-400">
            mes anterior: {prevSavingsRate === null ? '—' : `${prevSavingsRate.toFixed(0)}%`}
          </p>
        </div>
      </div>

      <div className="rounded-xl bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="font-medium text-gray-900">Últimos 12 meses</h3>
          <div className="flex gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-green-500" /> Ingresos
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-red-400" /> Gastos
            </span>
          </div>
        </div>
        <div className="flex items-end gap-1 sm:gap-2">
          {months.map((point) => (
            <div key={point.month} className="flex flex-1 flex-col items-center gap-1">
              <div className="flex h-40 w-full items-end justify-center gap-0.5">
                <div
                  className="w-2.5 rounded-t bg-green-500 sm:w-3"
                  style={{ height: `${(Number(point.income) / chartMax) * 100}%` }}
                  title={`Ingresos: ${money(point.income, currency)}`}
                />
                <div
                  className="w-2.5 rounded-t bg-red-400 sm:w-3"
                  style={{ height: `${(Number(point.expense) / chartMax) * 100}%` }}
                  title={`Gastos: ${money(point.expense, currency)}`}
                />
              </div>
              <span className="text-[10px] text-gray-500">{monthLabel(point.month)}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl bg-white p-5 shadow-sm">
          <h3 className="mb-4 font-medium text-gray-900">Gastos del mes por categoría</h3>
          {topCategories.length === 0 ? (
            <p className="text-sm text-gray-500">Sin gastos este mes.</p>
          ) : (
            <ul className="space-y-3">
              {topCategories.map((item) => (
                <li key={item.category_id ?? 'none'}>
                  <div className="mb-1 flex justify-between text-sm">
                    <span className="text-gray-700">{item.name}</span>
                    <span className="font-medium text-gray-900">
                      {money(item.total, currency)}
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
                    <div
                      className="h-full rounded-full bg-blue-600"
                      style={{ width: `${(Number(item.total) / topMax) * 100}%` }}
                    />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl bg-white p-5 shadow-sm">
          <h3 className="mb-4 font-medium text-gray-900">Patrimonio</h3>
          {patrimony && (
            <p
              className={`text-3xl font-semibold ${
                patrimony.total < 0 ? 'text-red-600' : 'text-gray-900'
              }`}
            >
              {money(patrimony.total, patrimony.base)}
            </p>
          )}
          <ul className="mt-3 space-y-1 text-sm text-gray-600">
            {networth.map((entry) => (
              <li key={entry.currency} className="flex justify-between">
                <span>{entry.currency}</span>
                <span className={Number(entry.net) < 0 ? 'text-red-600' : ''}>
                  {money(entry.net, entry.currency)}
                </span>
              </li>
            ))}
          </ul>
          {patrimony && patrimony.missing.length > 0 && (
            <p className="mt-2 text-xs text-amber-700">
              Sin tasa para {patrimony.missing.join(', ')}; no suma al total.
            </p>
          )}
          {ratesData?.fetched_at && (
            <p className="mt-2 text-xs text-gray-400">
              Tasas de cambio del {new Date(ratesData.fetched_at).toLocaleDateString('es-CO')}
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
