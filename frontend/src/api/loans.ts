import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'

export type LoanKind = 'borrowed' | 'lent'

export interface Loan {
  id: string
  name: string
  kind: LoanKind
  principal: string
  currency: string
  description: string
  is_closed: boolean
  paid_capital: string
  pending: string
}

export interface LoanIn {
  name: string
  kind: LoanKind
  principal: string
  currency: string
  description?: string
}

export interface PaymentIn {
  account_id: string
  amount: string
  interest_amount?: string | null
  date: string
  description?: string
}

export function useLoans() {
  return useQuery({ queryKey: ['loans'], queryFn: () => api<Loan[]>('/loans') })
}

function useInvalidateLoans() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: ['loans'] })
}

export function useCreateLoan() {
  const invalidate = useInvalidateLoans()
  return useMutation({
    mutationFn: (data: LoanIn) => api<Loan>('/loans', { method: 'POST', body: JSON.stringify(data) }),
    onSuccess: invalidate,
  })
}

export function useUpdateLoan() {
  const invalidate = useInvalidateLoans()
  return useMutation({
    mutationFn: ({ id, ...data }: { id: string } & Partial<LoanIn & { is_closed: boolean }>) =>
      api<Loan>(`/loans/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
    onSuccess: invalidate,
  })
}

export function useDeleteLoan() {
  const invalidate = useInvalidateLoans()
  return useMutation({
    mutationFn: (id: string) => api<void>(`/loans/${id}`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}

export function useCreatePayment() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ loanId, ...data }: { loanId: string } & PaymentIn) =>
      api(`/loans/${loanId}/payments`, { method: 'POST', body: JSON.stringify(data) }),
    onSuccess: () => {
      // el pago es una transacción: mueve saldos de cuentas y el listado
      queryClient.invalidateQueries({ queryKey: ['loans'] })
      queryClient.invalidateQueries({ queryKey: ['accounts'] })
      queryClient.invalidateQueries({ queryKey: ['transactions'] })
      queryClient.invalidateQueries({ queryKey: ['analytics'] })
    },
  })
}
