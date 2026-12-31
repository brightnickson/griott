'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import AppShell from '@/components/AppShell'
import api, { getApiErrorMessage } from '@/lib/api'
import type { Lead } from '@/types'

export default function LeadsPage() {
  const [items, setItems] = useState<Lead[]>([])
  const [search, setSearch] = useState('')
  const [submittedSearch, setSubmittedSearch] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
 
  const load = useCallback(async (term = '') => {
    setLoading(true)
    setError('')
    try {
      const response = await api.get('/leads', {
        params: { limit: 100, search: term || undefined },
      })
      setItems(response.data)
      setSubmittedSearch(term)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Leads could not be loaded.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  return <AppShell>
    <div className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div><p className="text-sm text-primary">Database</p><h1 className="text-3xl font-semibold mt-1">Verified business leads</h1></div>
      <form className="flex gap-2" onSubmit={event => { event.preventDefault(); void load(search) }}>
        <input className="field sm:w-72" placeholder="Search leads..." value={search} onChange={event => setSearch(event.target.value)}/>
        <button className="button-primary" disabled={loading}>{loading ? 'Searching…' : 'Search'}</button>
      </form>
    </div>
    {error && <div role="alert" className="panel mb-5 border-red-500/40 text-sm">
      <p className="font-medium">Could not load leads</p><p className="mt-1 text-muted-foreground">{error}</p>
      <button className="mt-3 text-primary underline" onClick={() => void load(search)}>Try again</button>
    </div>}
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {items.map(lead => <article key={lead.id} className="panel">
        <div className="flex items-start justify-between gap-3"><div><h2 className="font-semibold">{lead.business_name}</h2><p className="mt-1 text-sm text-muted-foreground">{lead.industry || 'Unclassified'}</p></div><span className="badge">{lead.verification_status}</span></div>
        <p className="mt-4 line-clamp-3 text-sm text-muted-foreground">{lead.description || 'No description available.'}</p>
        <div className="mt-5 flex items-center justify-between text-sm"><span>{[lead.city, lead.country].filter(Boolean).join(', ') || 'Location unknown'}</span>{lead.website && <a className="text-primary hover:underline" href={lead.website} target="_blank" rel="noreferrer">Website</a>}</div>
      </article>)}
    </div>
    {items.length === 0 && !error && <div className="panel py-12">
      <p className="text-center font-medium">{submittedSearch ? `No leads match “${submittedSearch}”.` : 'No leads found yet.'}</p>
      <div className="mx-auto mt-4 max-w-2xl text-sm text-muted-foreground">
        <p>This list contains company records that passed GRIOT’s current business verification checks. Open-ended discovery can also find people, listings, opportunities, and other page candidates; those remain in Research with their supporting evidence and are not automatically promoted to verified business leads.</p>
        <p className="mt-3">A source page may be blocked, aggregated, or missing enough evidence to identify a distinct business. Review each candidate and its original source before acting on it.</p>
        <div className="mt-4 flex flex-wrap justify-center gap-4">
          <Link className="text-primary underline" href="/searches">Inspect research results</Link>
          <Link className="text-primary underline" href="/discover">Start an open-ended search</Link>
        </div>
      </div>
    </div>}
  </AppShell>
}
