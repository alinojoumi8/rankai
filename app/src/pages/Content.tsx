import { useState } from 'react'
import {
  Search,
  Loader2,
  ChevronDown,
  ChevronUp,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Info,
  FileCode,
  Zap,
  BookOpen,
  Eye,
} from 'lucide-react'

/* ─── Types ─── */
interface ContentPage {
  url: string
  title: string
  meta_description: string
  word_count: number
  reading_time_minutes: number
  readability_score: number
  readability_label: string
  top_keywords: string[]
  needs_rewrite: boolean
  rewritten_title: string | null
  rewritten_meta: string | null
  rewritten_intro: string | null
}

interface ContentIssue {
  id: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  category: string
  title: string
  description: string
  affected_url?: string
}

interface ContentEngine {
  pages: ContentPage[]
  faq_schema: string | null
  content_score: number
  issues: ContentIssue[]
  highlights: string[]
}

interface ContentResults {
  job_id: string
  url: string
  pages_analyzed: number
  content_score: number
  eeat_score: number
  content_engine: ContentEngine
  content_quality: { score: number; grade: string; issues: unknown[]; highlights: string[] }
  eeat: { score: number; grade: string; issues: unknown[]; highlights: string[] }
  analyzed_at: string
}

/* ─── Helpers ─── */
function scoreColor(score: number): string {
  if (score >= 80) return '#4ADE80'
  if (score >= 60) return '#FACC15'
  if (score >= 40) return '#FB923C'
  return '#F87171'
}

function readabilityConfig(label: string): { cls: string; dot: string } {
  const l = label.toLowerCase()
  if (l === 'easy') return { cls: 'bg-green-500/15 text-green-400 border border-green-500/30', dot: 'bg-green-400' }
  if (l === 'medium') return { cls: 'bg-yellow-500/15 text-yellow-400 border border-yellow-500/30', dot: 'bg-yellow-400' }
  return { cls: 'bg-red-500/15 text-red-400 border border-red-500/30', dot: 'bg-red-400' }
}

function truncateUrl(url: string, max = 55): string {
  try {
    const u = new URL(url)
    const path = u.hostname + u.pathname
    return path.length > max ? path.slice(0, max) + '…' : path
  } catch {
    return url.length > max ? url.slice(0, max) + '…' : url
  }
}

/* ─── Severity badge (mirrors Analyzer) ─── */
const SEVERITY_CONFIG = {
  critical: { label: 'Critical', cls: 'bg-red-500/15 text-red-400 border border-red-500/30', icon: XCircle },
  high:     { label: 'High',     cls: 'bg-orange-500/15 text-orange-400 border border-orange-500/30', icon: AlertTriangle },
  medium:   { label: 'Medium',   cls: 'bg-yellow-500/15 text-yellow-400 border border-yellow-500/30', icon: AlertTriangle },
  low:      { label: 'Low',      cls: 'bg-blue-500/15 text-blue-400 border border-blue-500/30', icon: Info },
  info:     { label: 'Info',     cls: 'bg-gray-500/15 text-gray-400 border border-gray-500/30', icon: Info },
} as const

function SeverityBadge({ severity }: { severity: ContentIssue['severity'] }) {
  const cfg = SEVERITY_CONFIG[severity] ?? SEVERITY_CONFIG.info
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-mono text-[10px] uppercase tracking-wider ${cfg.cls}`}>
      <cfg.icon size={10} />
      {cfg.label}
    </span>
  )
}

/* ─── Issue Row ─── */
function IssueRow({ issue }: { issue: ContentIssue }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="border border-border-subtle rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-start gap-3 p-3 text-left hover:bg-bg-surface transition-colors"
      >
        <SeverityBadge severity={issue.severity} />
        <div className="flex-1 min-w-0">
          <p className="font-body text-sm text-text-primary leading-snug">{issue.title}</p>
          {issue.affected_url && (
            <p className="font-mono text-[10px] text-text-tertiary mt-0.5 truncate">{issue.affected_url}</p>
          )}
        </div>
        <span className="font-mono text-[10px] text-text-tertiary shrink-0 mt-0.5 px-1.5 py-0.5 rounded bg-bg-void border border-border-subtle">
          {issue.category}
        </span>
        {open
          ? <ChevronUp size={14} className="text-text-tertiary shrink-0 mt-0.5" />
          : <ChevronDown size={14} className="text-text-tertiary shrink-0 mt-0.5" />}
      </button>
      {open && (
        <div className="px-4 pb-4 bg-bg-void border-t border-border-subtle">
          <p className="font-body text-sm text-text-secondary mt-3">{issue.description}</p>
        </div>
      )}
    </div>
  )
}

/* ─── Rewrite diff row ─── */
function RewriteRow({ label, before, after }: { label: string; before: string; after: string }) {
  return (
    <div className="space-y-1">
      <p className="font-mono text-[10px] uppercase tracking-wider text-text-tertiary">{label}</p>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        <div className="bg-red-500/8 border border-red-500/20 rounded-lg p-2.5">
          <p className="font-mono text-[9px] text-red-400 uppercase tracking-wider mb-1">Before</p>
          <p className="font-body text-xs text-text-secondary leading-relaxed">{before}</p>
        </div>
        <div className="bg-green-500/8 border border-green-500/20 rounded-lg p-2.5">
          <p className="font-mono text-[9px] text-green-400 uppercase tracking-wider mb-1">After</p>
          <p className="font-body text-xs text-text-secondary leading-relaxed">{after}</p>
        </div>
      </div>
    </div>
  )
}

/* ─── Page Card ─── */
function PageCard({ page }: { page: ContentPage }) {
  const [rewriteOpen, setRewriteOpen] = useState(false)
  const rb = readabilityConfig(page.readability_label)
  const hasRewrites = page.needs_rewrite && (page.rewritten_title || page.rewritten_meta || page.rewritten_intro)

  return (
    <div className="bg-bg-void border border-border-subtle rounded-xl overflow-hidden">
      {/* Card header */}
      <div className="p-4 space-y-3">
        {/* URL + readability */}
        <div className="flex items-start justify-between gap-3">
          <p className="font-mono text-xs text-text-secondary leading-relaxed truncate flex-1">
            {truncateUrl(page.url)}
          </p>
          <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full font-mono text-[10px] uppercase tracking-wider shrink-0 ${rb.cls}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${rb.dot}`} />
            {page.readability_label}
          </span>
        </div>

        {/* Title */}
        <p className="font-display font-semibold text-sm text-text-primary leading-snug line-clamp-2">
          {page.title || <span className="text-text-tertiary italic">No title</span>}
        </p>

        {/* Stats row */}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5">
            <BookOpen size={11} className="text-text-tertiary" />
            <span className="font-mono text-[11px] text-text-secondary">
              {page.word_count.toLocaleString()} words
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <Eye size={11} className="text-text-tertiary" />
            <span className="font-mono text-[11px] text-text-secondary">
              {page.reading_time_minutes} min read
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <Zap size={11} className="text-text-tertiary" />
            <span className="font-mono text-[11px]" style={{ color: scoreColor(page.readability_score) }}>
              {page.readability_score}
            </span>
          </div>
        </div>

        {/* Keywords */}
        {page.top_keywords.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {page.top_keywords.slice(0, 8).map(kw => (
              <span
                key={kw}
                className="px-2 py-0.5 rounded-full bg-accent-primary/10 border border-accent-primary/20 font-mono text-[10px] text-accent-primary"
              >
                {kw}
              </span>
            ))}
          </div>
        )}

        {/* Rewrite needs badge (no rewrites available) */}
        {page.needs_rewrite && !hasRewrites && (
          <div className="flex items-center gap-1.5">
            <AlertTriangle size={11} className="text-yellow-400" />
            <span className="font-mono text-[10px] text-yellow-400">Needs rewrite</span>
          </div>
        )}
      </div>

      {/* AI Rewrites collapsible */}
      {hasRewrites && (
        <div className="border-t border-border-subtle">
          <button
            onClick={() => setRewriteOpen(o => !o)}
            className="w-full flex items-center justify-between px-4 py-2.5 hover:bg-bg-surface transition-colors"
          >
            <div className="flex items-center gap-2">
              <Zap size={12} className="text-accent-primary" />
              <span className="font-mono text-[11px] text-accent-primary uppercase tracking-wider">AI Rewrites</span>
            </div>
            {rewriteOpen
              ? <ChevronUp size={13} className="text-text-tertiary" />
              : <ChevronDown size={13} className="text-text-tertiary" />}
          </button>

          {rewriteOpen && (
            <div className="px-4 pb-4 space-y-4">
              {page.rewritten_title && (
                <RewriteRow
                  label="Title"
                  before={page.title}
                  after={page.rewritten_title}
                />
              )}
              {page.rewritten_meta && (
                <RewriteRow
                  label="Meta Description"
                  before={page.meta_description || '(none)'}
                  after={page.rewritten_meta}
                />
              )}
              {page.rewritten_intro && (
                <div className="space-y-1">
                  <p className="font-mono text-[10px] uppercase tracking-wider text-text-tertiary">New Intro</p>
                  <div className="bg-green-500/8 border border-green-500/20 rounded-lg p-3">
                    <p className="font-body text-xs text-text-secondary leading-relaxed">{page.rewritten_intro}</p>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

/* ─── FAQ Schema Card ─── */
function FaqSchemaCard({ schema }: { schema: string }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="bg-bg-surface border border-border-subtle rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between p-4 hover:bg-bg-void transition-colors"
      >
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-accent-primary/10 flex items-center justify-center">
            <FileCode size={13} className="text-accent-primary" />
          </div>
          <div className="text-left">
            <p className="font-display font-semibold text-sm text-text-primary">FAQ Schema (JSON-LD)</p>
            <p className="font-mono text-[10px] text-text-tertiary">Ready to embed in your &lt;head&gt;</p>
          </div>
        </div>
        {open
          ? <ChevronUp size={14} className="text-text-tertiary" />
          : <ChevronDown size={14} className="text-text-tertiary" />}
      </button>
      {open && (
        <div className="border-t border-border-subtle">
          <pre className="p-4 font-mono text-xs text-text-secondary overflow-x-auto whitespace-pre-wrap leading-relaxed bg-bg-void">
            {schema}
          </pre>
        </div>
      )}
    </div>
  )
}

/* ─── Score Tile ─── */
function ScoreTile({
  label,
  score,
  sub,
  icon: Icon,
}: {
  label: string
  score: number
  sub?: string
  icon: React.ElementType
}) {
  const color = scoreColor(score)
  return (
    <div className="flex flex-col items-center gap-2 p-5 rounded-xl bg-bg-void border border-border-subtle flex-1">
      <div className="flex items-center gap-2">
        <Icon size={13} style={{ color }} />
        <span className="font-mono text-[10px] uppercase tracking-[0.1em] text-text-tertiary">{label}</span>
      </div>
      <div className="flex items-baseline gap-1">
        <span className="font-mono text-4xl font-bold" style={{ color }}>{score}</span>
        <span className="font-mono text-sm text-text-tertiary">/100</span>
      </div>
      {sub && <p className="font-mono text-[10px] text-text-tertiary text-center">{sub}</p>}
    </div>
  )
}

/* ─── Results View ─── */
function ResultsView({ results }: { results: ContentResults }) {
  const { content_engine, content_score, eeat_score } = results
  const issues = content_engine.issues ?? []
  const highlights = content_engine.highlights ?? []

  const criticals = issues.filter(i => i.severity === 'critical').length
  const highs = issues.filter(i => i.severity === 'high').length

  return (
    <div className="space-y-8">

      {/* Meta line */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <span className="eyebrow block mb-1">Analysis Complete</span>
          <p className="font-mono text-sm text-text-secondary truncate max-w-[500px]">{results.url}</p>
          <p className="font-mono text-[11px] text-text-tertiary mt-0.5">
            {results.pages_analyzed} pages · {new Date(results.analyzed_at).toLocaleString()}
          </p>
        </div>
      </div>

      {/* Score tiles */}
      <div className="flex gap-4">
        <ScoreTile
          label="Content Score"
          score={content_score}
          sub={`Quality: ${results.content_quality.grade}`}
          icon={BookOpen}
        />
        <ScoreTile
          label="E-E-A-T Score"
          score={eeat_score}
          sub={`Grade: ${results.eeat.grade}`}
          icon={Eye}
        />
      </div>

      {/* Highlights */}
      {highlights.length > 0 && (
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4 space-y-2">
          <p className="font-mono text-[10px] uppercase tracking-wider text-text-tertiary mb-3">Highlights</p>
          {highlights.map((h, i) => (
            <div key={i} className="flex items-start gap-2">
              <CheckCircle size={13} className="text-green-400 shrink-0 mt-0.5" />
              <span className="font-body text-sm text-text-secondary">{h}</span>
            </div>
          ))}
        </div>
      )}

      {/* Pages grid */}
      {content_engine.pages.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold text-text-primary">
              Pages
              <span className="font-mono text-sm text-text-tertiary ml-2 font-normal">
                ({content_engine.pages.length})
              </span>
            </h2>
            <span className="font-mono text-[11px] text-text-tertiary">
              {content_engine.pages.filter(p => p.needs_rewrite).length} need rewrite
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {content_engine.pages.map(page => (
              <PageCard key={page.url} page={page} />
            ))}
          </div>
        </div>
      )}

      {/* FAQ Schema */}
      {content_engine.faq_schema && (
        <div className="space-y-3">
          <h2 className="font-display font-semibold text-text-primary">Generated Schema</h2>
          <FaqSchemaCard schema={content_engine.faq_schema} />
        </div>
      )}

      {/* Issues */}
      {issues.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center gap-3 flex-wrap">
            <h2 className="font-display font-semibold text-text-primary">
              Issues
              <span className="font-mono text-sm text-text-tertiary ml-2 font-normal">
                ({issues.length})
              </span>
            </h2>
            {criticals > 0 && (
              <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-red-500/15 text-red-400 border border-red-500/30">
                {criticals} critical
              </span>
            )}
            {highs > 0 && (
              <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-orange-500/15 text-orange-400 border border-orange-500/30">
                {highs} high
              </span>
            )}
          </div>
          <div className="space-y-2">
            {issues.map(issue => (
              <IssueRow key={issue.id} issue={issue} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

/* ─── Main Page ─── */
export default function Content() {
  const [url, setUrl] = useState('')
  const [maxPages, setMaxPages] = useState(5)
  const [includeAiRewrites, setIncludeAiRewrites] = useState(true)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [results, setResults] = useState<ContentResults | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = url.trim()
    if (!trimmed) return
    const withProtocol = trimmed.startsWith('http') ? trimmed : `https://${trimmed}`

    setLoading(true)
    setError(null)
    setResults(null)

    try {
      const res = await fetch('http://localhost:8000/api/v1/content/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url: withProtocol,
          max_pages: maxPages,
          include_ai_rewrites: includeAiRewrites,
        }),
      })

      if (!res.ok) {
        let msg = `Error ${res.status}`
        try {
          const body = await res.json()
          msg = body?.detail ?? body?.message ?? msg
        } catch {
          // ignore parse failure
        }
        throw new Error(msg)
      }

      const data: ContentResults = await res.json()
      setResults(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unexpected error occurred.')
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    setResults(null)
    setError(null)
    setLoading(false)
  }

  return (
    <div className="pt-24 pb-20 section-container max-w-[900px]">

      {/* Header */}
      <div className="mb-10 text-center">
        <span className="eyebrow block mb-4">Content Engine</span>
        <h1 className="font-display text-[clamp(32px,4vw,52px)] font-bold leading-[1.1] tracking-[-0.02em] text-text-primary mb-4">
          Rewrite for AI Search
        </h1>
        <p className="font-body text-lg text-text-secondary max-w-xl mx-auto">
          Analyze your content for readability, E-E-A-T signals, and AI search optimization.
          Get instant rewrites for titles, meta descriptions, and intros.
        </p>
      </div>

      {/* Input form */}
      <div className="bg-bg-surface border border-border-subtle rounded-2xl p-6 mb-8">
        <form onSubmit={handleSubmit} className="space-y-5">

          {/* URL row */}
          <div className="flex gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-text-tertiary" size={16} />
              <input
                type="text"
                value={url}
                onChange={e => setUrl(e.target.value)}
                placeholder="https://yourwebsite.com"
                disabled={loading}
                className="w-full bg-bg-void border border-border-subtle rounded-xl pl-11 pr-4 py-3.5 font-mono text-sm text-text-primary placeholder-text-tertiary focus:outline-none focus:border-accent-primary transition-colors disabled:opacity-50"
              />
            </div>
            <button
              type="submit"
              disabled={loading || !url.trim()}
              className="btn-primary whitespace-nowrap disabled:opacity-50 disabled:cursor-not-allowed disabled:scale-100 px-6"
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <Loader2 size={14} className="animate-spin" />
                  Analyzing…
                </span>
              ) : (
                'ANALYZE'
              )}
            </button>
          </div>

          {/* Options row */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-1">

            {/* Max pages slider */}
            <div>
              <label className="font-mono text-xs text-text-tertiary block mb-2">
                Max pages to scan: <span className="text-text-secondary font-semibold">{maxPages}</span>
              </label>
              <input
                type="range"
                min={1}
                max={20}
                value={maxPages}
                onChange={e => setMaxPages(Number(e.target.value))}
                disabled={loading}
                className="w-full accent-accent-primary disabled:opacity-50"
              />
              <div className="flex justify-between font-mono text-[10px] text-text-tertiary mt-1">
                <span>1 (fast)</span>
                <span>20 (thorough)</span>
              </div>
            </div>

            {/* AI rewrites toggle */}
            <div className="flex items-start gap-3 pt-1">
              <input
                type="checkbox"
                id="ai-rewrites"
                checked={includeAiRewrites}
                onChange={e => setIncludeAiRewrites(e.target.checked)}
                disabled={loading}
                className="mt-1 accent-accent-primary"
              />
              <label htmlFor="ai-rewrites" className="cursor-pointer">
                <p className="font-mono text-xs text-text-secondary">AI Rewrites</p>
                <p className="font-mono text-[10px] text-text-tertiary">
                  Generate optimized titles, meta descriptions, and intros
                </p>
              </label>
            </div>
          </div>
        </form>

        {/* Error */}
        {error && (
          <div className="mt-5 flex items-start gap-3 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
            <XCircle size={16} className="text-red-400 shrink-0 mt-0.5" />
            <p className="font-mono text-xs text-red-400">{error}</p>
          </div>
        )}
      </div>

      {/* Loading state */}
      {loading && (
        <div className="flex flex-col items-center justify-center gap-4 py-20">
          <Loader2 size={32} className="text-accent-primary animate-spin" />
          <p className="font-mono text-sm text-text-secondary">Analyzing content…</p>
          <p className="font-mono text-[11px] text-text-tertiary">
            Crawling up to {maxPages} page{maxPages !== 1 ? 's' : ''}
          </p>
        </div>
      )}

      {/* Results */}
      {results && !loading && (
        <div className="space-y-4">
          {/* New scan button */}
          <div className="flex justify-end">
            <button
              onClick={handleReset}
              className="font-mono text-xs text-accent-primary px-3 py-1.5 border border-accent-primary/30 rounded-lg hover:bg-accent-primary/10 transition-colors"
            >
              New Analysis
            </button>
          </div>
          <ResultsView results={results} />
        </div>
      )}

      {/* Empty state feature hints */}
      {!loading && !results && !error && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-4">
          {[
            { icon: BookOpen,  label: 'Readability',    desc: 'Scores, reading time, keyword density' },
            { icon: Zap,       label: 'AI Rewrites',    desc: 'Better titles, metas, and intros' },
            { icon: FileCode,  label: 'FAQ Schema',     desc: 'Auto-generated JSON-LD for rich results' },
          ].map(({ icon: Icon, label, desc }) => (
            <div key={label} className="bg-bg-surface border border-border-subtle rounded-xl p-4 flex gap-3">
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
