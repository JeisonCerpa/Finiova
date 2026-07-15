import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'

export interface Goal {
  id: string
  name: string
  account_id: string
  target_amount: string
  target_date: string | null
  current_amount: string
  currency: string
}

export interface GoalIn {
  name: string
  account_id: string
  target_amount: string
  target_date?: string | null
}

export function useGoals() {
  return useQuery({ queryKey: ['goals'], queryFn: () => api<Goal[]>('/goals') })
}

function useInvalidateGoals() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: ['goals'] })
}

export function useCreateGoal() {
  const invalidate = useInvalidateGoals()
  return useMutation({
    mutationFn: (data: GoalIn) => api<Goal>('/goals', { method: 'POST', body: JSON.stringify(data) }),
    onSuccess: invalidate,
  })
}

export function useUpdateGoal() {
  const invalidate = useInvalidateGoals()
  return useMutation({
    mutationFn: ({ id, ...data }: { id: string } & Partial<GoalIn>) =>
      api<Goal>(`/goals/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
    onSuccess: invalidate,
  })
}

export function useDeleteGoal() {
  const invalidate = useInvalidateGoals()
  return useMutation({
    mutationFn: (id: string) => api<void>(`/goals/${id}`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}
