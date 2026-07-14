import { useQuery } from '@tanstack/react-query'
import { api, setTokens, type TokenPair } from './client'

export interface User {
  id: string
  email: string
  name: string
  base_currency: string
}

export async function login(email: string, password: string) {
  const pair = await api<TokenPair>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  setTokens(pair)
}

export async function register(email: string, password: string, name: string) {
  const pair = await api<TokenPair>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password, name }),
  })
  setTokens(pair)
}

export function useMe() {
  return useQuery({ queryKey: ['me'], queryFn: () => api<User>('/users/me'), retry: false })
}
