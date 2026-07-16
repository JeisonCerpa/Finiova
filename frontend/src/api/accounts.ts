import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'

export type AccountType = 'cash' | 'bank' | 'credit_card' | 'savings' | 'investment'

export interface Account {
  id: string
  name: string
  type: AccountType
  currency: string
  initial_balance: string
  is_archived: boolean
  credit_limit: string | null
  balance: string
}

export interface AccountIn {
  name: string
  type: AccountType
  currency: string
  initial_balance: string
  credit_limit?: string | null
}

export interface Networth {
  currency: string
  assets: string
  debts: string
  net: string
}

export function useNetworth() {
  return useQuery({
    queryKey: ['networth'],
    queryFn: () => api<Networth[]>('/accounts/networth'),
  })
}

export function useAccounts() {
  return useQuery({ queryKey: ['accounts'], queryFn: () => api<Account[]>('/accounts') })
}

function useInvalidateAccounts() {
  const queryClient = useQueryClient()
  return () => {
    queryClient.invalidateQueries({ queryKey: ['accounts'] })
    queryClient.invalidateQueries({ queryKey: ['networth'] })
  }
}

export function useAdjustBalance() {
  const invalidate = useInvalidateAccounts()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, new_balance }: { id: string; new_balance: string }) =>
      api(`/accounts/${id}/adjust`, { method: 'POST', body: JSON.stringify({ new_balance }) }),
    onSuccess: () => {
      invalidate()
      queryClient.invalidateQueries({ queryKey: ['transactions'] })
      queryClient.invalidateQueries({ queryKey: ['categories'] })
      queryClient.invalidateQueries({ queryKey: ['analytics'] })
    },
  })
}

export function useCreateAccount() {
  const invalidate = useInvalidateAccounts()
  return useMutation({
    mutationFn: (data: AccountIn) =>
      api<Account>('/accounts', { method: 'POST', body: JSON.stringify(data) }),
    onSuccess: invalidate,
  })
}

export function useUpdateAccount() {
  const invalidate = useInvalidateAccounts()
  return useMutation({
    mutationFn: ({ id, ...data }: { id: string } & Partial<AccountIn & { is_archived: boolean }>) =>
      api<Account>(`/accounts/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
    onSuccess: invalidate,
  })
}

export function useDeleteAccount() {
  const invalidate = useInvalidateAccounts()
  return useMutation({
    mutationFn: (id: string) => api<void>(`/accounts/${id}`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}
