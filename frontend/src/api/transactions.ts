import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'

export type TransactionKind = 'income' | 'expense' | 'transfer'

export interface Transaction {
  id: string
  account_id: string
  kind: TransactionKind
  amount: string
  currency: string
  category_id: string | null
  transfer_account_id: string | null
  transfer_amount: string | null
  date: string
  description: string
}

export interface TransactionPage {
  items: Transaction[]
  total: number
  page: number
  size: number
}

export interface TransactionIn {
  account_id: string
  kind: TransactionKind
  amount: string
  category_id?: string | null
  transfer_account_id?: string | null
  transfer_amount?: string | null
  date: string
  description?: string
}

export interface TransactionFilters {
  account_id?: string
  category_id?: string
  kind?: TransactionKind
  from?: string
  to?: string
  page?: number
  size?: number
}

export function useTransactions(filters: TransactionFilters) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  return useQuery({
    queryKey: ['transactions', params.toString()],
    queryFn: () => api<TransactionPage>(`/transactions?${params}`),
  })
}

function useInvalidate() {
  const queryClient = useQueryClient()
  // las transacciones mueven los saldos de las cuentas (y con ellos el patrimonio y los préstamos)
  return () => {
    queryClient.invalidateQueries({ queryKey: ['transactions'] })
    queryClient.invalidateQueries({ queryKey: ['accounts'] })
    queryClient.invalidateQueries({ queryKey: ['networth'] })
    queryClient.invalidateQueries({ queryKey: ['loans'] })
    queryClient.invalidateQueries({ queryKey: ['analytics'] })
  }
}

export function useCreateTransaction() {
  const invalidate = useInvalidate()
  return useMutation({
    mutationFn: (data: TransactionIn) =>
      api<Transaction>('/transactions', { method: 'POST', body: JSON.stringify(data) }),
    onSuccess: invalidate,
  })
}

export function useDeleteTransaction() {
  const invalidate = useInvalidate()
  return useMutation({
    mutationFn: (id: string) => api<void>(`/transactions/${id}`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}
