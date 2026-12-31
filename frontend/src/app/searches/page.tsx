'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import AppShell from '@/components/AppShell'
import api, { getApiErrorMessage } from '@/lib/api'
import type { Search } from '@/types'

type SearchResultItem = {
  id: string
  url: string
  title?: string
  snippet?: string
  crawl_status: string
  crawl_error?: string
  lead_extraction?: {
    status?: string
    reason?: string
  } | null
}

type SearchResults = {
  search_id: string
  search_status: string
  search_intent?: string
  target_type?: string
  entity_type?: string
  plan_confidence?: number
  lead_count: number
  crawl_counts: Record<string, number>
  items: SearchResultItem[]
  candidates: Array<{
    id: string
    target_type: string
    label: string
    summary?: string
    source_url: string
    match_score?: number
    evidence: {
      intent?: string
      intent_evidence?: { type?: string; quote?: string; note?: string }
      page_excerpt?: string
      search_snippet?: string
      contact_note?: string | null
    }
    public_contacts: Array<{ type: string; value: string }>
  }>
  total: number
}

function needsRefresh(results: SearchResults) {
  return ['pending', 'running'].includes(results.search_status)
    || results.items.some(item =>
      ['pending', 'crawling'].includes(item.crawl_status)
      || item.lead_extraction?.status === 'pending',
    )
}

export default function SearchesPage() {
  const [items, setItems] = useState<Search[]>([])
  const [loadError, setLoadError] = useState('')
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [results, setResults] = useState<Record<string, SearchResults>>({})
  const [detailErrors, setDetailErrors] = useState<Record<string, string>>({})
  const [loadingId, setLoadingId] = useState<string | null>(null)

  const loadSearches = useCallback(async () => {
    setLoadError('')
    try {
      const response = await api.get('/searches', { params: { limit: 100 } })
      setItems(response.data)
    } catch (error) {
      setLoadError(getApiErrorMessage(error, 'Research history could not be loaded.'))
    }
  }, [])

  const loadResults = useCallback(async (searchId: string) => {
    setLoadingId(searchId)
    setDetailErrors(current => ({ ...current, [searchId]: '' }))
    try {
      const response = await api.get(`/searches/${searchId}/results`, {
        params: { limit: 100 },
      })
      setResults(current => ({ ...current, [searchId]: response.data }))
    } catch (error) {
      setDetailErrors(current => ({
        ...current,
        [searchId]: getApiErrorMessage(error, 'Search results could not be loaded.'),
      }))
    } finally {
      setLoadingId(current => current === searchId ? null : current)
    }
  }, [])

  useEffect(() => {
    void loadSearches()
  }, [loadSearches])

  useEffect(() => {
    const searchId = new URLSearchParams(window.location.search).get('search')
    if (searchId) {
      setExpandedId(searchId)
      void loadResults(searchId)
    }
  }, [loadResults])

  useEffect(() => {
    if (!expandedId || !results[expandedId] || !needsRefresh(results[expandedId])) return
    const timer = window.setInterval(() => void loadResults(expandedId), 4000)
    return () => window.clearInterval(timer)
  }, [expandedId, results, loadResults])

  async function toggleDetails(searchId: string) {
    if (expandedId === searchId) {
      setExpandedId(null)
      return
    }
    setExpandedId(searchId)
    if (!results[searchId]) await loadResults(searchId)
  }

  return <AppShell>
    <div className="mb-7 flex items-end justify-between gap-4">
      <div><p className="text-sm text-primary">History</p><h1 className="text-3xl font-semibold mt-1">Research history</h1></div>
      <button className="button-primary" onClick={() => void loadSearches()}>Refresh</button>
    </div>
    {loadError && <div role="alert" className="panel mb-5 border-red-500/40 text-sm">
      <p className="font-medium">Could not load research history</p><p className="mt-1 text-muted-foreground">{loadError}</p>
      <button className="mt-3 text-primary underline" onClick={() => void loadSearches()}>Try again</button>
    </div>}
    <div className="panel overflow-hidden p-0">
      <div className="overflow-x-auto"><table className="w-full text-sm">
        <thead className="border-b border-border text-left text-muted-foreground"><tr><th className="p-4">Query</th><th className="p-4">Search</th><th className="p-4">Target</th><th className="p-4">Pages found</th><th className="p-4">Created</th><th className="p-4">Details</th></tr></thead>
        <tbody>{items.map(search => <tr key={search.id} className="border-b border-border last:border-0">
          <td className="p-4 font-medium">{search.original_query}</td>
          <td className="p-4"><span className="badge">{search.status}</span></td>
          <td className="p-4">{search.target_count}</td>
          <td className="p-4">{search.actual_count}</td>
          <td className="p-4 text-muted-foreground">{new Date(search.created_at).toLocaleDateString()}</td>
          <td className="p-4"><button
            className="text-primary underline"
            aria-expanded={expandedId === search.id}
            onClick={() => void toggleDetails(search.id)}
          >{expandedId === search.id ? 'Hide' : 'Inspect pages'}</button></td>
        </tr>)}</tbody>
      </table></div>
      {items.length === 0 && !loadError && <p className="empty p-8">No research records found. Start a discovery search to see its page and lead results here.</p>}
    </div>

    {expandedId && <section className="panel mt-5" aria-live="polite">
      {(() => {
        const search = items.find(item => item.id === expandedId)
        const detail = results[expandedId]
        if (!search) return null
        if (detailErrors[expandedId]) return <div role="alert">
          <h2 className="font-semibold">{search.original_query}</h2>
          <p className="mt-2 text-sm text-red-300">{detailErrors[expandedId]}</p>
          <button className="mt-3 text-primary underline" onClick={() => void loadResults(expandedId)}>Try again</button>
        </div>
        if (!detail) return <p className="text-sm text-muted-foreground">{loadingId === expandedId ? 'Loading page results…' : 'No page details available yet.'}</p>

        const crawlCounts = detail.crawl_counts || {}
        const crawlFailures = crawlCounts.failed || 0
        const activeCrawls = (crawlCounts.pending || 0) + (crawlCounts.crawling || 0)
        const skippedLeads = detail.items.filter(item => item.lead_extraction?.status === 'skipped').length
        const leadChecksPending = detail.items.some(item => item.lead_extraction?.status === 'pending')
        const noLeadsYet = detail.lead_count === 0
        const isBuyerSearch = detail.search_intent === 'buyer'
        const isCompanySellerSearch = detail.search_intent === 'seller'
          && ['company', 'organization'].includes(detail.entity_type || '')

        return <>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-semibold">{search.original_query}</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                {detail.total} pages found · {detail.candidates?.length || 0} evidence-backed candidates · {crawlCounts.completed || 0} crawled · {crawlFailures} failed{isCompanySellerSearch ? ` · ${detail.lead_count} company leads` : ''}
              </p>
            </div>
            <button className="text-sm text-primary underline" disabled={loadingId === expandedId} onClick={() => void loadResults(expandedId)}>
              {loadingId === expandedId ? 'Refreshing…' : 'Refresh results'}
            </button>
          </div>

          {search.status === 'failed' && <p role="alert" className="mt-4 text-sm text-red-300">
            Search did not complete: {search.error_message || 'The search provider could not return results.'}
          </p>}
          {detail.total === 0 && search.status === 'completed' && <div className="mt-4 rounded-lg bg-secondary p-4 text-sm">
            <p className="font-medium">Search finished, but returned no pages.</p>
            <p className="mt-1 text-muted-foreground">Try naming a specific business type and city or country, then run the search again.</p>
          </div>}
          {isBuyerSearch && detail.total > 0 && <div className="mt-4 rounded-lg bg-secondary p-4 text-sm">
            <p className="font-medium">Potential buyer-demand evidence — review each source.</p>
            <p className="mt-1 text-muted-foreground">These are public pages returned by web search, not confirmed purchasing decisions. Check the original notice, eligibility, status, and deadline directly with the issuing organization. Buyer-intent searches do not create seller leads.</p>
          </div>}
          <div className="mt-4 rounded-lg bg-secondary p-4 text-sm">
            <p className="font-medium">Interpreted as: {detail.target_type || 'matching results'} · {detail.search_intent || 'general search'}</p>
            <p className="mt-1 text-muted-foreground">This is an automatic query interpretation, not a verified fact. Match score reflects search-result ranking, not a probability.</p>
            {detail.search_intent === 'qualification' && <p className="mt-2 text-muted-foreground">For qualification searches, course catalogs and provider marketing pages are excluded unless the page contains person-centered completion or credential evidence.</p>}
          </div>
          {isCompanySellerSearch && noLeadsYet && detail.total > 0 && activeCrawls === 0 && !leadChecksPending && <div className="mt-4 rounded-lg bg-secondary p-4 text-sm">
            <p className="font-medium">Pages were found, but no leads were verified from them.</p>
            <p className="mt-1 text-muted-foreground">
              GRIOT only creates a lead when a page provides verifiable business evidence. Booking sites, directories, blocked pages, and pages without organization data may not qualify.
              {skippedLeads > 0 ? ` ${skippedLeads} crawled page${skippedLeads === 1 ? ' was' : 's were'} skipped because business evidence was missing.` : ''}
            </p>
            <p className="mt-2 text-muted-foreground">Workaround: prefer official operator websites over booking marketplaces. A completed search means web pages were found; it does not mean leads were created.</p>
            <Link className="mt-3 inline-block text-primary underline" href="/discover?query=independent%20car%20hire%20companies%20in%20Accra%20Ghana%20official%20website%20contact%20address">Try a more targeted operator search</Link>
          </div>}

          {(detail.candidates || []).length > 0 && <section className="mt-6">
            <h3 className="font-semibold">Evidence-backed candidates ({detail.candidates.length})</h3>
            <ul className="mt-3 divide-y divide-border">
              {detail.candidates.map(candidate => <li key={candidate.id} className="py-4 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h4 className="font-medium">{candidate.label}</h4>
                  <span className="badge">source-page candidate</span>
                  <span className="badge">{candidate.target_type}</span>
                  {candidate.evidence?.intent_evidence?.type && <span className="badge">page signal {candidate.evidence.intent_evidence.type}</span>}
                </div>
                {candidate.summary && <p className="mt-2 text-sm text-muted-foreground">{candidate.summary}</p>}
                {candidate.evidence?.intent_evidence?.quote && <blockquote className="mt-2 border-l-2 border-primary pl-3 text-sm">“{candidate.evidence.intent_evidence.quote}”</blockquote>}
                {candidate.evidence?.intent_evidence?.note && <p className="mt-1 text-xs text-muted-foreground">{candidate.evidence.intent_evidence.note}</p>}
                {candidate.match_score != null && <p className="mt-2 text-xs text-muted-foreground">Search ranking score: {candidate.match_score.toFixed(2)} (not a probability)</p>}
                {candidate.public_contacts.length > 0 && <p className="mt-2 break-all text-sm">Public page contacts: {candidate.public_contacts.map(contact => `${contact.type}: ${contact.value}`).join(' · ')}</p>}
                {candidate.evidence?.contact_note && <p className="mt-2 text-xs text-muted-foreground">{candidate.evidence.contact_note}</p>}
                <a className="mt-2 block break-all text-sm text-primary underline" href={candidate.source_url} target="_blank" rel="noreferrer">View source evidence: {candidate.source_url}</a>
              </li>)}
            </ul>
          </section>}

          <ul className="mt-5 divide-y divide-border">
            {detail.items.map(page => <li key={page.id} className="py-4 first:pt-0 last:pb-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{page.title || page.url}</span>
                <span className="badge">{page.crawl_status}</span>
                {page.lead_extraction?.status && <span className="badge">{isBuyerSearch ? 'buyer candidate page' : `lead ${page.lead_extraction.status}`}</span>}
              </div>
              <a className="mt-1 block break-all text-sm text-primary underline" href={page.url} target="_blank" rel="noreferrer">{page.url}</a>
              {page.crawl_error && <p className="mt-2 text-sm text-amber-200">Crawl issue: {page.crawl_error}</p>}
              {page.crawl_status === 'failed' && !page.crawl_error && <p className="mt-2 text-sm text-amber-200">This page failed to crawl, but the failure detail was not saved for this older search. Try another result or submit the search again.</p>}
              {page.lead_extraction?.reason && <p className="mt-2 text-sm text-muted-foreground">{page.lead_extraction.reason}</p>}
              {!page.lead_extraction && page.crawl_status === 'completed' && <p className="mt-2 text-sm text-muted-foreground">Lead extraction details were not recorded for this older search.</p>}
            </li>)}
          </ul>
          {activeCrawls > 0 || leadChecksPending ? <p className="mt-4 text-sm text-muted-foreground">Crawling and lead checks are still running; this panel refreshes automatically.</p> : null}
        </>
      })()}
    </section>}
  </AppShell>
}
