'use client'

import { useCallback, useEffect, useState } from 'react'
import AppShell from '@/components/AppShell'
import api, { getApiErrorMessage } from '@/lib/api'
import type { Search } from '@/types'

export default function DashboardPage() {
  const [searches, setSearches] = useState<Search[]>([])
  const [leads, setLeads] = useState<any[]>([])
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setError('')
    try {
      const [searchResponse, leadResponse] = await Promise.all([
        api.get('/searches', { params: { limit: 5 } }),
        api.get('/leads', { params: { limit: 5 } }),
      ])
      setSearches(searchResponse.data)
      setLeads(leadResponse.data)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Dashboard data could not be loaded.'))
    }
  }, [])

  useEffect(() => { void load() }, [load])

  return <AppShell><div className="mb-8"><p className="text-sm text-primary">Overview</p><h1 className="text-3xl font-semibold mt-1">Intelligence dashboard</h1></div>
    {error && <div role="alert" className="panel mb-5 border-red-500/40 text-sm"><p>{error}</p><button className="mt-2 text-primary underline" onClick={() => void load()}>Try again</button></div>}
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {[['Total searches', searches.length], ['Leads discovered', leads.length], ['Completed', searches.filter(s => s.status === 'completed').length], ['Running', searches.filter(s => s.status === 'running').length]].map(([label, value]) => <div key={label as string} className="panel"><p className="text-sm text-muted-foreground">{label}</p><p className="mt-3 text-3xl font-semibold">{value}</p></div>)}
    </div>
    <div className="mt-6 grid gap-6 xl:grid-cols-[1.4fr_1fr]"><section className="panel"><h2 className="text-lg font-semibold mb-5">Recent research</h2>{searches.length ? <div className="space-y-3">{searches.map(s => <div key={s.id} className="flex items-center justify-between border-b border-border pb-3 last:border-0"><div><p className="font-medium">{s.original_query}</p><p className="text-xs text-muted-foreground mt-1">{s.actual_count} results</p></div><span className="badge">{s.status}</span></div>)}</div> : <p className="empty">No searches yet.</p>}</section>
      <section className="panel"><h2 className="text-lg font-semibold mb-5">Latest leads</h2>{leads.length ? <div className="space-y-3">{leads.map(l => <div key={l.id} className="border-b border-border pb-3 last:border-0"><p className="font-medium">{l.business_name}</p><p className="text-xs text-muted-foreground mt-1">{l.industry || 'Unclassified'} · {l.country || 'Unknown region'}</p></div>)}</div> : <p className="empty">No leads discovered yet.</p>}</section>
    </div>
  </AppShell>
}
