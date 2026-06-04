import { useState } from 'react'
import {
  Search, Loader2, Globe, Clock, BookOpen, TrendingUp,
  ExternalLink, AlertTriangle, Info, CheckCircle, XCircle,
  BarChart3, Link,
} from 'lucide-react'

/* ─── Types ─── */
interface InternalPage {
  url: string
  pagerank: number
  inbound_count: number
  outbound_count: number
}

interface OutboundDomain {
  domain: string
  count: number
  nofollow: boolean
}

interface BacklinkIssue {
  id: string
  severity: string
  category: string
  title: string
  description: string
}

interface BacklinkResults {
  job_id: string
  url: string
  domain: string
  internal_pages: InternalPage[]
  outbound_domains: OutboundDomain[]
  outbound_total: number
  unique_outbound_domains: number
  common_crawl_pages: number
  wayback_snapshots: number
  first_seen_date: string | null
  wikipedia_mentions: number
  domain_authority_score: number
  domain_authority_grade: string
  highlights: string[]
  issues: BacklinkIssue[]
  analyzed_at: string
}

type TabId = 'authority' | 'internal' | 'outbound' | 'signals'

/* ─── Helpers ─── */
function truncateUrl(url: string, max = 50): string {
  if (url.length <= max) return url
  return url.slice(0, max) + '...'
}

function scoreColor(score: number): string {
  if (score >= 80) return '#4ADE80'
  if (score >= 60) return '#FACC15'
  if (score >= 40) return '#FB923C'
  return '#F87171'
}

function gradeColor(grade: string): string {
  if (grade === 'A') return '#4ADE80'
  if (grade === 'B') return '#FACC15'
  if (grade === 'C') return '#FB923C'
  return '#F87171'
}

const SEVERITY_CONFIG: Record<string, { label: string; cls: string; Icon: React.ElementType }> = {
  critical: { label: 'Critical', cls: 'bg-red-500/15 text-red-400 border border-red-500/30',     Icon: XCircle },
  high:     { label: 'High',     cls: 'bg-orange-500/15 text-orange-400 border border-orange-500/30', Icon: AlertTriangle },
  medium:   { label: 'Medium',   cls: 'bg-yellow-500/15 text-yellow-400 border border-yellow-500/30', Icon: AlertTriangle },
  low:      { label: 'Low',      cls: 'bg-blue-500/15 text-blue-400 border border-blue-500/30',   Icon: Info },
  info:     { label: 'Info',     cls: 'bg-gray-500/15 text-gray-400 border border-gray-500/30',   Icon: Info },
}

/* ─── Severity Badge ─── */
function SeverityBadge({ severity }: { severity: string }) {
  const cfg = SEVERITY_CONFIG[severity] ?? SEVERITY_CONFIG.info
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-mono text-[10px] uppercase tracking-wider ${cfg.cls}`}>
      <cfg.Icon size={10} />
      {cfg.label}
    </span>
  )
}

/* ─── Authority Tab ─── */
function AuthorityTab({ results }: { results: BacklinkResults }) {
  const score = results.domain_authority_score
  const grade = results.domain_authority_grade
  const color = scoreColor(score)

  const stats = [
    { label: 'Common Crawl Pages', value: results.common_crawl_pages.toLocaleString() },
    { label: 'Wayback Snapshots',  value: results.wayback_snapshots.toLocaleString() },
    { label: 'Wikipedia Mentions', value: results.wikipedia_mentions.toLocaleString() },
    {
      label: 'First Seen',
      value: results.first_seen_date
        ? new Date(results.first_seen_date).getFullYear().toString()
        : 'Unknown',
    },
  ]

  return (
    <div className="space-y-6">
      {/* Big score */}
      <div className="bg-bg-surface border border-border-subtle rounded-2xl p-6">
        <p className="eyebrow mb-4">Domain Authority</p>
        <div className="flex items-center gap-6">
          <div className="flex items-baseline gap-2">
            <span className="font-mono text-7xl font-bold" style={{ color }}>
              {score}
            </span>
            <span className="font-mono text-xl text-text-tertiary">/100</span>
          </div>
          <div className="flex flex-col gap-1">
            <span
              className="font-mono text-3xl font-bold px-3 py-1 rounded-lg border"
              style={{
                color: gradeColor(grade),
                borderColor: `${gradeColor(grade)}40`,
                background: `${gradeColor(grade)}15`,
              }}
            >
              {grade}
            </span>
            <span className="font-mono text-xs text-text-tertiary">Grade</span>
          </div>
        </div>
        {/* Score bar */}
        <div className="mt-4 h-2 bg-bg-void rounded-full overflow-hidden border border-border-subtle">
          <div
            className="h-full rounded-full transition-all duration-1000"
            style={{
              width: `${score}%`,
              background: 'linear-gradient(90deg, #00D4FF, #C9F31D)',
            }}
          />
        </div>
      </div>

      {/* Stat grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {stats.map(({ label, value }) => (
          <div
            key={label}
            className="bg-bg-surface border border-border-subtle rounded-xl p-4 text-center hover:border-border-active/30 transition-colors"
          >
            <p className="font-mono text-2xl font-bold text-accent-primary">{value}</p>
            <p className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider mt-1">{label}</p>
          </div>
        ))}
      </div>

      {/* Highlights */}
      {results.highlights.length > 0 && (
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-5 space-y-3">
          <p className="eyebrow">Highlights</p>
          <ul className="space-y-2">
            {results.highlights.map((h, i) => (
              <li key={i} className="flex items-start gap-2">
                <CheckCircle size={13} className="text-green-400 shrink-0 mt-0.5" />
                <span className="font-body text-sm text-text-secondary">{h}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Issues */}
      {results.issues.length > 0 && (
        <div className="space-y-2">
          <p className="eyebrow mb-3">Issues Found ({results.issues.length})</p>
          {results.issues.map(issue => (
            <div
              key={issue.id}
              className="bg-bg-surface border border-border-subtle rounded-xl p-4 space-y-2"
            >
              <div className="flex items-start gap-3 flex-wrap">
                <SeverityBadge severity={issue.severity} />
                <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-bg-void text-text-tertiary border border-border-subtle uppercase tracking-wider">
                  {issue.category}
                </span>
              </div>
              <p className="font-display font-semibold text-sm text-text-primary">{issue.title}</p>
              <p className="font-body text-sm text-text-secondary">{issue.description}</p>
            </div>
          ))}
        </div>
      )}

      {results.issues.length === 0 && (
        <div className="flex items-center gap-3 p-4 bg-green-500/10 border border-green-500/30 rounded-xl">
          <CheckCircle size={16} className="text-green-400 shrink-0" />
          <p className="font-body text-sm text-green-400">No issues detected in this analysis.</p>
        </div>
      )}
    </div>
  )
}

/* ─── Internal Links Tab ─── */
function InternalLinksTab({ results }: { results: BacklinkResults }) {
  const pages = [...results.internal_pages]
    .sort((a, b) => b.pagerank - a.pagerank)
    .slice(0, 20)

  const maxPr = pages.length > 0 ? pages[0].pagerank : 1

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 p-3 bg-blue-500/10 border border-blue-500/30 rounded-xl">
        <Info size={13} className="text-blue-400 shrink-0" />
        <p className="font-mono text-xs text-blue-400">
          Internal PageRank shows which pages are most authoritative within your site
        </p>
      </div>

      {pages.length === 0 ? (
        <div className="text-center py-12 text-text-tertiary font-mono text-sm">
          No internal pages found.
        </div>
      ) : (
        <div className="bg-bg-surface border border-border-subtle rounded-xl overflow-hidden">
          {/* Table header */}
          <div className="grid grid-cols-[1fr_160px_80px_80px] gap-3 px-4 py-2.5 border-b border-border-subtle bg-bg-void">
            <span className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider">URL</span>
            <span className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider">Internal PageRank</span>
            <span className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider text-right">Inbound</span>
            <span className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider text-right">Outbound</span>
          </div>

          {/* Table rows */}
          <div className="divide-y divide-border-subtle">
            {pages.map((page, i) => {
              const pct = maxPr > 0 ? (page.pagerank / maxPr) * 100 : 0
              const color = scoreColor(pct)
              return (
                <div
                  key={i}
                  className="grid grid-cols-[1fr_160px_80px_80px] gap-3 px-4 py-3 items-center hover:bg-bg-void/50 transition-colors"
                >
                  {/* URL */}
                  <a
                    href={page.url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-1.5 min-w-0 group"
                  >
                    <ExternalLink size={11} className="text-text-tertiary group-hover:text-accent-primary shrink-0 transition-colors" />
                    <span className="font-mono text-xs text-text-secondary group-hover:text-accent-primary truncate transition-colors">
                      {truncateUrl(page.url)}
                    </span>
                  </a>

                  {/* PageRank bar */}
                  <div className="flex items-center gap-2">
                    <div className="flex-1 h-1.5 bg-bg-void rounded-full overflow-hidden border border-border-subtle">
                      <div
                        className="h-full rounded-full transition-all duration-700"
                        style={{ width: `${pct}%`, backgroundColor: color }}
                      />
                    </div>
                    <span
                      className="font-mono text-[10px] shrink-0 w-8 text-right"
                      style={{ color }}
                    >
                      {pct.toFixed(0)}%
                    </span>
                  </div>

                  {/* Inbound */}
                  <p className="font-mono text-xs text-text-secondary text-right">{page.inbound_count}</p>

                  {/* Outbound */}
                  <p className="font-mono text-xs text-text-secondary text-right">{page.outbound_count}</p>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}

/* ─── Outbound Links Tab ─── */
function OutboundLinksTab({ results }: { results: BacklinkResults }) {
  const domains = results.outbound_domains.slice(0, 30)

  return (
    <div className="space-y-4">
      {/* Stats row */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4 text-center hover:border-border-active/30 transition-colors">
          <p className="font-mono text-3xl font-bold text-accent-primary">{results.outbound_total.toLocaleString()}</p>
          <p className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider mt-1">Total Outbound Links</p>
        </div>
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4 text-center hover:border-border-active/30 transition-colors">
          <p className="font-mono text-3xl font-bold text-accent-primary">{results.unique_outbound_domains.toLocaleString()}</p>
          <p className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider mt-1">Unique Domains</p>
        </div>
      </div>

      {domains.length === 0 ? (
        <div className="text-center py-12 text-text-tertiary font-mono text-sm">
          No outbound domains found.
        </div>
      ) : (
        <div className="bg-bg-surface border border-border-subtle rounded-xl overflow-hidden">
          {/* Table header */}
          <div className="grid grid-cols-[1fr_100px_80px] gap-3 px-4 py-2.5 border-b border-border-subtle bg-bg-void">
            <span className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider">Domain</span>
            <span className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider text-right">Links</span>
            <span className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider text-center">Type</span>
          </div>

          {/* Table rows */}
          <div className="divide-y divide-border-subtle">
            {domains.map((d, i) => (
              <div
                key={i}
                className="grid grid-cols-[1fr_100px_80px] gap-3 px-4 py-3 items-center hover:bg-bg-void/50 transition-colors"
              >
                <div className="flex items-center gap-2 min-w-0">
                  <Globe size={11} className="text-text-tertiary shrink-0" />
                  <span className="font-mono text-xs text-text-secondary truncate">{d.domain}</span>
                </div>
                <p className="font-mono text-xs text-text-secondary text-right">{d.count}</p>
                <div className="flex justify-center">
                  {d.nofollow ? (
                    <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-yellow-500/15 text-yellow-400 border border-yellow-500/30 uppercase tracking-wider">
                      nofollow
                    </span>
                  ) : (
                    <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-green-500/15 text-green-400 border border-green-500/30 uppercase tracking-wider">
                      follow
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

/* ─── Signals Tab ─── */
function SignalsTab({ results }: { results: BacklinkResults }) {
  const signals = [
    {
      Icon: Globe,
      title: 'Common Crawl Index',
      value: results.common_crawl_pages.toLocaleString(),
      valueLabel: 'pages indexed',
      description:
        'Common Crawl is a non-profit that regularly crawls the web and provides free datasets. A higher indexed page count indicates broader web presence and discoverability.',
      accent: '#00D4FF',
    },
    {
      Icon: Clock,
      title: 'Wayback Machine',
      value: results.wayback_snapshots.toLocaleString(),
      valueLabel: 'snapshots',
      description: results.first_seen_date
        ? `This domain has been archived since ${new Date(results.first_seen_date).toLocaleDateString('en-US', { year: 'numeric', month: 'long' })}. More snapshots signal domain longevity and historical credibility.`
        : 'Snapshot history shows domain longevity. More snapshots signal a well-established web presence and historical credibility.',
      accent: '#A78BFA',
    },
    {
      Icon: BookOpen,
      title: 'Wikipedia Presence',
      value: results.wikipedia_mentions.toLocaleString(),
      valueLabel: results.wikipedia_mentions === 1 ? 'mention' : 'mentions',
      description:
        'Wikipedia citations indicate that authoritative editors consider this domain a credible source. Even a single mention carries a strong E-E-A-T signal for search engines.',
      accent: '#4ADE80',
    },
    {
      Icon: TrendingUp,
      title: 'Domain Authority Score',
      value: results.domain_authority_score.toString(),
      valueLabel: `/ 100 — Grade ${results.domain_authority_grade}`,
      description:
        'Composite score (0–100) calculated from Common Crawl page count, Wayback snapshot history, Wikipedia mentions, and site age. Serves as a free proxy for traditional domain authority metrics.',
      accent: scoreColor(results.domain_authority_score),
    },
  ]

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      {signals.map(({ Icon, title, value, valueLabel, description, accent }) => (
        <div
          key={title}
          className="bg-bg-surface border border-border-subtle rounded-2xl p-5 space-y-3 hover:border-border-active/30 transition-colors"
        >
          <div className="flex items-center gap-3">
            <div
              className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0"
              style={{ background: `${accent}18`, border: `1px solid ${accent}30` }}
            >
              <Icon size={15} style={{ color: accent }} />
            </div>
            <p className="font-display font-semibold text-text-primary text-sm">{title}</p>
          </div>

          <div className="flex items-baseline gap-2">
            <span className="font-mono text-3xl font-bold" style={{ color: accent }}>
              {value}
            </span>
            <span className="font-mono text-xs text-text-tertiary">{valueLabel}</span>
          </div>

          <p className="font-body text-sm text-text-secondary leading-relaxed">{description}</p>
        </div>
      ))}
    </div>
  )
}

/* ─── Main Backlinks Page ─── */
export default function Backlinks() {
  const [url, setUrl]             = useState('')
  const [maxPages, setMaxPages]   = useState(10)
  const [loading, setLoading]     = useState(false)
  const [error, setError]         = useState<string | null>(null)
  const [results, setResults]     = useState<BacklinkResults | null>(null)
  const [activeTab, setActiveTab] = useState<TabId>('authority')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = url.trim()
    if (!trimmed) return

    const withProtocol = trimmed.startsWith('http') ? trimmed : `https://${trimmed}`

    setLoading(true)
    setError(null)
    setResults(null)

    try {
      const res = await fetch('http://localhost:8000/api/v1/backlinks/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: withProtocol, max_pages: maxPages }),
      })

      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error((body as { detail?: string }).detail ?? `Server error ${res.status}`)
      }

      const data: BacklinkResults = await res.json()
      setResults(data)
      setActiveTab('authority')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unexpected error occurred.')
    } finally {
      setLoading(false)
    }
  }

  const TABS: { id: TabId; label: string; Icon: React.ElementType }[] = [
    { id: 'authority', label: 'Authority',      Icon: BarChart3 },
    { id: 'internal',  label: 'Internal Links', Icon: Link },
    { id: 'outbound',  label: 'Outbound Links', Icon: ExternalLink },
    { id: 'signals',   label: 'Signals',        Icon: Globe },
  ]

  return (
    <div className="pt-24 pb-20 section-container max-w-[900px]">

      {/* ── Header ── */}
      <div className="mb-10 text-center">
        <span className="eyebrow block mb-4">Backlink Intelligence</span>
        <h1 className="font-display text-[clamp(32px,4vw,52px)] font-bold leading-[1.1] tracking-[-0.02em] text-text-primary mb-4">
          Link Profile Analysis
        </h1>
        <p className="font-body text-lg text-text-secondary max-w-xl mx-auto">
          Free link analysis powered by public web signals — no third-party API required.
        </p>
      </div>

      {/* ── Input Form ── */}
      <div className="bg-bg-surface border border-border-subtle rounded-2xl p-6 mb-4">
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* URL input row */}
          <div className="flex gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-text-tertiary" size={16} />
              <input
                type="text"
                value={url}
                onChange={e => setUrl(e.target.value)}
                placeholder="https://yourwebsite.com"
                className="w-full bg-bg-void border border-border-subtle rounded-xl pl-11 pr-4 py-3.5 font-mono text-sm text-text-primary placeholder-text-tertiary focus:outline-none focus:border-accent-primary transition-colors"
                disabled={loading}
              />
            </div>
            <button
              type="submit"
              disabled={loading || !url.trim()}
              className="btn-primary whitespace-nowrap disabled:opacity-50 disabled:cursor-not-allowed disabled:scale-100 px-6 flex items-center gap-2"
            >
              {loading ? (
                <>
                  <Loader2 size={14} className="animate-spin" />
                  Analyzing…
                </>
              ) : (
                'ANALYZE'
              )}
            </button>
          </div>

          {/* Max pages slider */}
          <div>
            <label className="font-mono text-xs text-text-tertiary block mb-2">
              Max pages to crawl:{' '}
              <span className="text-text-secondary">{maxPages}</span>
            </label>
            <input
              type="range"
              min={1}
              max={30}
              value={maxPages}
              onChange={e => setMaxPages(Number(e.target.value))}
              className="w-full accent-accent-primary"
              disabled={loading}
            />
            <div className="flex justify-between font-mono text-[10px] text-text-tertiary mt-1">
              <span>1 (fast)</span>
              <span>30 (thorough)</span>
            </div>
          </div>
        </form>

        {/* Error banner */}
        {error && (
          <div className="mt-4 flex items-start gap-3 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
            <XCircle size={16} className="text-red-400 shrink-0 mt-0.5" />
            <p className="font-mono text-xs text-red-400">{error}</p>
          </div>
        )}
      </div>

      {/* ── Note Banner ── */}
      <div className="flex items-start gap-3 p-4 border border-blue-500/25 rounded-xl mb-8" style={{ background: 'rgba(59,130,246,0.06)' }}>
        <Info size={14} className="text-blue-400 shrink-0 mt-0.5" />
        <p className="font-body text-xs text-text-secondary leading-relaxed">
          This analysis uses{' '}
          <span className="text-text-primary font-semibold">internal link data</span> from your
          site crawl plus free public signals (Common Crawl, Wayback Machine, SSL records).
          For full external backlink data, a third-party API (e.g. Ahrefs, Majestic) is needed.
        </p>
      </div>

      {/* ── Loading State ── */}
      {loading && (
        <div className="flex flex-col items-center justify-center py-20 gap-5">
          <div className="relative">
            <div className="w-16 h-16 rounded-full border border-border-subtle bg-bg-surface flex items-center justify-center">
              <Link size={20} className="text-accent-primary" />
            </div>
            <Loader2
              size={64}
              className="absolute inset-0 animate-spin text-accent-primary opacity-40"
              strokeWidth={1}
            />
          </div>
          <div className="text-center">
            <p className="font-display font-semibold text-text-primary">Analyzing link profile…</p>
            <p className="font-mono text-xs text-text-tertiary mt-1">
              Crawling internal links + querying public indexes
            </p>
          </div>
        </div>
      )}

      {/* ── Results ── */}
      {results && !loading && (
        <div className="space-y-6">
          {/* Domain header */}
          <div className="bg-bg-surface border border-border-subtle rounded-2xl p-5">
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div>
                <span className="eyebrow block mb-1">Analysis Complete</span>
                <h2 className="font-display text-xl font-bold text-text-primary">{results.domain}</h2>
                <p className="font-mono text-xs text-text-tertiary mt-1 truncate max-w-[500px]">
                  {results.url}
                </p>
              </div>
              <button
                onClick={() => { setResults(null); setUrl('') }}
                className="font-mono text-xs text-accent-primary px-3 py-1.5 border border-accent-primary/30 rounded-lg hover:bg-accent-primary/10 transition-colors"
              >
                New Analysis
              </button>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex gap-1 bg-bg-surface rounded-xl p-1 border border-border-subtle overflow-x-auto w-full">
            {TABS.map(({ id, label, Icon }) => (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`flex items-center gap-1.5 px-4 py-2 rounded-lg font-mono text-xs uppercase tracking-wider transition-colors whitespace-nowrap flex-1 justify-center ${
                  activeTab === id
                    ? 'bg-accent-primary text-bg-void'
                    : 'text-text-secondary hover:text-text-primary'
                }`}
              >
                <Icon size={11} />
                {label}
              </button>
            ))}
          </div>

          {/* Tab content */}
          {activeTab === 'authority' && <AuthorityTab results={results} />}
          {activeTab === 'internal'  && <InternalLinksTab results={results} />}
          {activeTab === 'outbound'  && <OutboundLinksTab results={results} />}
          {activeTab === 'signals'   && <SignalsTab results={results} />}
        </div>
      )}

      {/* ── Empty state ── */}
      {!results && !loading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[
            { Icon: BarChart3,    label: 'Domain Authority',   desc: 'Composite score from public web signals' },
            { Icon: Link,         label: 'Internal PageRank',  desc: 'Discover which pages carry most internal authority' },
            { Icon: ExternalLink, label: 'Outbound Profile',   desc: 'See where your site links — follow vs nofollow' },
            { Icon: Globe,        label: 'Public Signals',     desc: 'Common Crawl, Wayback Machine, Wikipedia' },
          ].map(({ Icon, label, desc }) => (
            <div
              key={label}
              className="bg-bg-surface border border-border-subtle rounded-xl p-4 flex gap-3 hover:border-border-active/30 transition-colors"
            >
              <div className="w-8 h-8 rounded-lg bg-accent-primary/10 flex items-center justify-center shrink-0">
                <Icon size={14} className="text-accent-primary" />
              </div>
              <div>
                <p className="font-display font-semibold text-sm text-text-primary">{label}</p>
                <p className="font-body text-xs text-text-tertiary mt-0.5">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
