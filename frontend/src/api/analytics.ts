import { useQuery } from '@tanstack/react-query'
import { api } from './client'

export interface MonthlyPoint {
  month: string
  income: string
  expense: string
}

export interface Monthly {
  months: MonthlyPoint[]
  currency: string
  missing_rates: string[]
}

export interface CategoryTotal {
  category_id: string | null
  name: string
  total: string
}

export interface ByCategory {
  items: CategoryTotal[]
  currency: string
  missing_rates: string[]
}

export interface Rates {
  base: string
  fetched_at: string | null
  rates: Record<string, string>
}

export function useMonthly(months = 12) {
  return useQuery({
    queryKey: ['analytics', 'monthly', months],
    queryFn: () => api<Monthly>(`/analytics/monthly?months=${months}`),
  })
}

export function useByCategory(from: string, to: string, kind: 'income' | 'expense' = 'expense') {
  return useQuery({
    queryKey: ['analytics', 'by-category', from, to, kind],
    queryFn: () => api<ByCategory>(`/analytics/by-category?from=${from}&to=${to}&kind=${kind}`),
  })
}

export function useRates() {
  return useQuery({ queryKey: ['rates'], queryFn: () => api<Rates>('/rates') })
}
