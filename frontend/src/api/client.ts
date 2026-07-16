const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export interface TokenPair {
  access_token: string
  refresh_token: string
}

// access token en memoria; solo el refresh va a localStorage
let accessToken: string | null = null

export function setTokens(pair: TokenPair) {
  accessToken = pair.access_token
  localStorage.setItem('refresh_token', pair.refresh_token)
}

export function clearTokens() {
  accessToken = null
  localStorage.removeItem('refresh_token')
}

export function hasSession(): boolean {
  return localStorage.getItem('refresh_token') !== null
}

async function tryRefresh(): Promise<boolean> {
  const refreshToken = localStorage.getItem('refresh_token')
  if (!refreshToken) return false
  const res = await fetch(`${API_URL}/api/v1/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken }),
  })
  if (!res.ok) {
    clearTokens()
    return false
  }
  setTokens(await res.json())
  return true
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const doFetch = () =>
    fetch(`${API_URL}/api/v1${path}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        ...options.headers,
      },
    })

  let res = await doFetch()
  if (res.status === 401 && (await tryRefresh())) res = await doFetch()

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Error inesperado')
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export async function downloadFile(path: string, filename: string) {
  const doFetch = () =>
    fetch(`${API_URL}/api/v1${path}`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    })

  let res = await doFetch()
  if (res.status === 401 && (await tryRefresh())) res = await doFetch()
  if (!res.ok) throw new Error('No se pudo descargar el archivo')

  const url = URL.createObjectURL(await res.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}
