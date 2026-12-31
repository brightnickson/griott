'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import AppShell from '@/components/AppShell'
import api, { getApiErrorMessage } from '@/lib/api'

export default function DiscoverPage() {
  const [query, setQuery] = useState('')
  const [target, setTarget] = useState(20)
  const [message, setMessage] = useState('')
  const [searchId, setSearchId] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const initialQuery = new URLSearchParams(window.location.search).get('query')
    if (initialQuery) setQuery(initialQuery)
  }, [])

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setMessage('')
    setSearchId('')
    setError('')
    try {
      const { data } = await api.post('/searches', { query, target_count: target })
      setSearchId(data.id)
      setMessage('Search accepted. GRIOT inferred a discovery strategy from your request. Results and supporting pages are processed in the background.')
      setQuery('')
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'The search could not be started. Please try again.'))
    } finally {
      setLoading(false)
    }
  }

  return <AppShell><div className="max-w-3xl"><p className="text-sm text-primary">Discovery</p><h1 className="text-3xl font-semibold mt-1 mb-2">Find what you’re looking for</h1><p className="text-muted-foreground mb-8">Describe the people, organizations, listings, opportunities, or other results you want. GRIOT will infer a search strategy and show the source evidence it finds.</p>
    <form onSubmit={submit} className="panel">
      <label className="block text-sm font-medium mb-2">Describe what you want to find</label><textarea className="field min-h-32 resize-y" placeholder="e.g. People in Ghana selling Toyota vehicles; organizations seeking solar contractors; people who completed beginner AI courses" value={query} onChange={e => setQuery(e.target.value)} required minLength={3}/>
      <p className="mt-2 text-sm text-muted-foreground">GRIOT uses public, accessible sources and keeps each result linked to its evidence. Some sites restrict automated access; social platforms require permitted access, and results can include inferred matches that you should verify.</p>
      <div className="mt-5 flex flex-col gap-4 sm:flex-row sm:items-end"><div className="sm:w-64"><label className="block text-sm font-medium mb-2">Results to request (up to 20 per search)</label><input type="number" className="field" value={target} min={1} max={20} onChange={e => setTarget(Math.min(20, Math.max(1, Number(e.target.value))))}/></div><button disabled={loading} className="button-primary sm:ml-auto">{loading ? 'Starting...' : 'Start discovery'}</button></div>
      {message && <div role="status" className="mt-5 rounded-lg bg-secondary px-4 py-3 text-sm">{message}{searchId && <p className="mt-2"><Link className="text-primary underline" href={`/searches?search=${searchId}`}>View this search and its results</Link></p>}</div>}
      {error && <div role="alert" className="mt-5 rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm"><p>{error}</p><p className="mt-2 text-muted-foreground">Check your connection. If searches keep failing, open Research to inspect provider errors or try a more specific industry and location.</p></div>}
    </form><div className="mt-6 grid gap-4 sm:grid-cols-3"><div className="panel"><p className="font-medium">Interpret</p><p className="text-sm text-muted-foreground mt-2">Infer the target type, intent, and useful search terms from your wording.</p></div><div className="panel"><p className="font-medium">Discover</p><p className="text-sm text-muted-foreground mt-2">Search indexed public pages and crawl only where access is allowed.</p></div><div className="panel"><p className="font-medium">Review evidence</p><p className="text-sm text-muted-foreground mt-2">Inspect candidate matches, source links, evidence, and public contact details.</p></div></div>
  </div></AppShell>
}
