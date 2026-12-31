'use client'

import { useState } from 'react'
import api, { getApiErrorMessage } from '@/lib/api'
import { useAuthStore } from '@/store/authStore'

export default function LoginPage() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const setAuth = useAuthStore((state) => state.setAuth)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const { data } = await api.post('/auth/login', { username, password })
      localStorage.setItem('access_token', data.access_token)
      setAuth(data.user, data.access_token)
      window.location.href = '/dashboard'
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Unable to sign in. Check your credentials and try again.'))
    } finally { setLoading(false) }
  }

  return <main className="min-h-screen grid place-items-center p-5"><form onSubmit={submit} className="w-full max-w-md rounded-2xl border border-border bg-card p-7 shadow-2xl">
    <div className="h-11 w-11 rounded-xl bg-primary flex items-center justify-center font-bold mb-5">G</div>
    <h1 className="text-2xl font-semibold">Welcome back</h1><p className="text-sm text-muted-foreground mt-1 mb-7">Sign in to GRIOT intelligence workspace</p>
    {error && <div className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</div>}
    <label className="block text-sm mb-2">Username or email</label><input className="field mb-4" value={username} onChange={(e) => setUsername(e.target.value)} required />
    <label className="block text-sm mb-2">Password</label><input type="password" className="field mb-6" value={password} onChange={(e) => setPassword(e.target.value)} required />
    <button disabled={loading} className="button-primary w-full">{loading ? 'Signing in...' : 'Sign in'}</button>
  </form></main>
}
