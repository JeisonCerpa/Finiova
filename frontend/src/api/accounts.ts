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
  balance: string
}

export interface AccountIn {
  name: string
  type: AccountType
  currency: string
  initial_balance: string
}

export function useAccounts() {
  return useQuery({ queryKey: ['accounts'], queryFn: () => api<Account[]>('/accounts') })
}

function useInvalidateAccounts() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: ['accounts'] })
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
