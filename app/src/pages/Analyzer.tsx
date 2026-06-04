import { useState, useEffect, useRef, memo } from 'react'
import { Search, Loader2, CheckCircle, AlertTriangle, XCircle, Info, Download, FileJson, FileText, ChevronDown, ChevronUp, Zap, Shield, BookOpen, TrendingUp, Users, BarChart3 } from 'lucide-react'
import { useAnalysis, type AnalysisStage } from '../api/useAnalysis'
import { analysisApi } from '../api/analysis'
import type { IssueItem, DimensionScore, AnalysisResults } from '../api/types'

/* ─── Gauge Arc (reused pattern from LiveScorePreview) ─── */
const GaugeArc = memo(function GaugeArc({
  percentage, color, animate,
}: { percentage: number; color: string; animate: boolean }) {
  const size = 72
  const sw = 6
  const radius = (size - sw) / 2
  const circ = 2 * Math.PI * radius
  const dash = circ - (percentage / 100) * circ
  const [offset, setOffset] = useState(circ)

  useEffect(() => {
    if (!animate) return
    const t = setTimeout(() => setOffset(dash), 100)
    return () => clearTimeout(t)
  }, [animate, dash])

  return (
    <svg width={size} height={size / 2} viewBox={`0 0 ${size} ${size / 2}`} className="overflow-visible">
      <path d={`M ${sw / 2} ${size / 2} A ${radius} ${radius} 0 0 1 ${size - sw / 2} ${size / 2}`}
        fill="none" stroke="rgba(255,255,255,0.07)" strokeWidth={sw} strokeLinecap="round" />
      <path d={`M ${sw / 2} ${size / 2} A ${radius} ${radius} 0 0 1 ${size - sw / 2} ${size / 2}`}
        fill="none" stroke={color} strokeWidth={sw} strokeLinecap="round"
        strokeDasharray={circ} strokeDashoffset={offset}
        style={{ transition: 'stroke-dashoffset 1.4s cubic-bezier(0.16,1,0.3,1)' }} />
    </svg>
  )
})

/* ─── Score Tile ─── */
function ScoreTile({ label, score, grade, color, icon: Icon, animate }: {
  label: string; score: number; grade: string; color: string; icon: React.ElementType; animate: boolean
}) {
  const [display, setDisplay] = useState(0)
  useEffect(() => {
    if (!animate || score === 0) { setDisplay(score); return }
    const dur = 1400
    const steps = 40
    const interval = dur / steps
    let step = 0
    const timer = setInterval(() => {
      step++
      const t = step / steps
      const eased = 1 - Math.pow(1 - t, 3)
      setDisplay(Math.round(eased * score))
      if (step >= steps) { clearInterval(timer); setDisplay(score) }
    }, interval)
    return () => clearInterval(timer)
  }, [animate, score])

  return (
    <div className="flex flex-col items-center gap-2 p-4 rounded-xl bg-bg-void border border-border-subtle hover:border-border-active/30 transition-colors">
      <div className="flex items-center gap-2">
        <Icon size={13} style={{ color }} />
        <span className="font-mono text-[10px] uppercase tracking-[0.1em] text-text-tertiary">{label}</span>
      </div>
      <div className="flex items-baseline gap-1">
        <span className="font-mono text-4xl font-bold" style={{ color }}>{display}</span>
        <span className="font-mono text-sm text-text-tertiary">/100</span>
      </div>
      <span className="font-mono text-xs font-semibold" style={{ color }}>{grade}</span>
      <GaugeArc percentage={score} color={color} animate={animate} />
    </div>
  )
}

/* ─── Severity badge ─── */
const SEVERITY_CONFIG = {
  critical: { label: 'Critical', cls: 'bg-red-500/15 text-red-400 border border-red-500/30', icon: XCircle },
  high: { label: 'High', cls: 'bg-orange-500/15 text-orange-400 border border-orange-500/30', icon: AlertTriangle },
  medium: { label: 'Medium', cls: 'bg-yellow-500/15 text-yellow-400 border border-yellow-500/30', icon: AlertTriangle },
  low: { label: 'Low', cls: 'bg-blue-500/15 text-blue-400 border border-blue-500/30', icon: Info },
  info: { label: 'Info', cls: 'bg-gray-500/15 text-gray-400 border border-gray-500/30', icon: Info },
} as const

function SeverityBadge({ severity }: { severity: IssueItem['severity'] }) {
  const cfg = SEVERITY_CONFIG[severity] || SEVERITY_CONFIG.info
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-mono text-[10px] uppercase tracking-wider ${cfg.cls}`}>
      <cfg.icon size={10} />
      {cfg.label}
    </span>
  )
}

/* ─── Issue Row ─── */
function IssueRow({ issue }: { issue: IssueItem }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="border border-border-subtle rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-start gap-3 p-3 text-left hover:bg-bg-surface-elevated transition-colors"
      >
        <SeverityBadge severity={issue.severity} />
        <div className="flex-1 min-w-0">
          <p className="font-body text-sm text-text-primary leading-snug">{issue.title}</p>
          {issue.affected_url && (
            <p className="font-mono text-[10px] text-text-tertiary mt-0.5 truncate">{issue.affected_url}</p>
          )}
        </div>
        {open ? <ChevronUp size={14} className="text-text-tertiary shrink-0 mt-0.5" /> : <ChevronDown size={14} className="text-text-tertiary shrink-0 mt-0.5" />}
      </button>
      {open && (
        <div className="px-4 pb-4 space-y-3 bg-bg-surface-elevated border-t border-border-subtle">
          <p className="font-body text-sm text-text-secondary mt-3">{issue.description}</p>
          {issue.recommended_fix && (
            <div>
              <p className="font-mono text-[10px] uppercase tracking-wider text-accent-primary mb-1">Recommended Fix</p>
              <p className="font-body text-sm text-text-secondary">{issue.recommended_fix}</p>
            </div>
          )}
          {issue.code_example && (
            <pre className="bg-bg-void border border-border-subtle rounded-lg p-3 font-mono text-xs text-text-secondary overflow-x-auto whitespace-pre-wrap">
              {issue.code_example}
            </pre>
          )}
        </div>
      )}
    </div>
  )
}

/* ─── Progress Bar ─── */
function ProgressBar({ progress, stage }: { progress: number; stage: AnalysisStage }) {
  const STAGE_LABELS: Record<AnalysisStage, string> = {
    idle: '',
    queued: 'Queued...',
    crawling: 'Crawling pages...',
    analyzing: 'Running analysis engines...',
    scoring: 'Calculating scores...',
    ai_insights: 'Generating AI insights...',
    complete: 'Analysis complete',
    failed: 'Analysis failed',
  }

  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <span className="font-mono text-xs text-text-secondary">{STAGE_LABELS[stage]}</span>
        <span className="font-mono text-xs text-accent-primary">{progress}%</span>
      </div>
      <div className="h-1.5 bg-border-subtle rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{
            width: `${progress}%`,
            background: 'linear-gradient(90deg, #00D4FF, #C9F31D)',
          }}
        />
      </div>
    </div>
  )
}

/* ─── AI Markdown Renderer (simple) ─── */
function AIMarkdown({ text }: { text: string }) {
  if (!text) return null
  const lines = text.split('\n')
  return (
    <div className="space-y-2 font-body text-sm text-text-secondary leading-relaxed">
      {lines.map((line, i) => {
        if (line.startsWith('### '))
          return <h3 key={i} className="font-display font-semibold text-text-primary text-base mt-4">{line.slice(4)}</h3>
        if (line.startsWith('## '))
          return <h2 key={i} className="font-display font-semibold text-text-primary text-lg mt-5">{line.slice(3)}</h2>
        if (line.startsWith('**') && line.endsWith('**') && line.length > 4)
          return <p key={i} className="font-semibold text-text-primary">{line.slice(2, -2)}</p>
        if (line.startsWith('```'))
          return null
        if (line.startsWith('- ') || line.startsWith('* '))
          return <li key={i} className="ml-4 list-disc text-text-secondary">{line.slice(2)}</li>
        if (line.trim() === '')
          return <div key={i} className="h-2" />
        // Inline code
        const parts = line.split(/(`[^`]+`)/)
        return (
          <p key={i}>
            {parts.map((part, j) =>
              part.startsWith('`') && part.endsWith('`')
                ? <code key={j} className="font-mono text-xs bg-bg-void px-1.5 py-0.5 rounded text-accent-primary">{part.slice(1, -1)}</code>
                : part
            )}
          </p>
        )
      })}
    </div>
  )
}

/* ─── Dimension Panel ─── */
function DimensionPanel({ dim, label }: { dim: DimensionScore; label: string }) {
  const [open, setOpen] = useState(false)
  const criticals = dim.issues.filter(i => i.severity === 'critical').length
  const highs = dim.issues.filter(i => i.severity === 'high').length

  return (
    <div className="border border-border-subtle rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between p-4 text-left hover:bg-bg-surface-elevated transition-colors"
      >
        <div className="flex items-center gap-3">
          <span className="font-display font-semibold text-text-primary">{label}</span>
          {criticals > 0 && <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-red-500/15 text-red-400 border border-red-500/30">{criticals} critical</span>}
          {highs > 0 && <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-orange-500/15 text-orange-400 border border-orange-500/30">{highs} high</span>}
        </div>
        <div className="flex items-center gap-3">
          <span className="font-mono text-sm font-bold" style={{ color: scoreColor(dim.score) }}>{dim.score}/100</span>
          {open ? <ChevronUp size={14} className="text-text-tertiary" /> : <ChevronDown size={14} className="text-text-tertiary" />}
        </div>
      </button>
      {open && (
        <div className="p-4 border-t border-border-subtle space-y-4">
          {dim.highlights.length > 0 && (
            <div className="space-y-1">
              {dim.highlights.map((h, i) => (
                <div key={i} className="flex items-start gap-2">
                  <CheckCircle size={13} className="text-status-success shrink-0 mt-0.5" />
                  <span className="font-body text-sm text-text-secondary">{h}</span>
                </div>
              ))}
            </div>
          )}
          <div className="space-y-2">
            {dim.issues.map(issue => <IssueRow key={issue.id} issue={issue} />)}
          </div>
        </div>
      )}
    </div>
  )
}

function scoreColor(score: number): string {
  if (score >= 80) return '#4ADE80'
  if (score >= 60) return '#FACC15'
  if (score >= 40) return '#FB923C'
  return '#F87171'
}

const DIMS = [
  { key: 'technical_seo' as const, label: 'Technical SEO', icon: Shield },
  { key: 'content_quality' as const, label: 'Content Quality', icon: BookOpen },
  { key: 'ai_readiness' as const, label: 'AI Search Readiness', icon: Zap },
  { key: 'performance' as const, label: 'Performance', icon: TrendingUp },
  { key: 'eeat' as const, label: 'E-E-A-T', icon: Users },
]

/* ─── Results View ─── */
function ResultsView({ results, jobId, technicalInsights, contentInsights }: {
  results: AnalysisResults
  jobId: string
  technicalInsights: string
  contentInsights: string
}) {
  const overall = results.scores.overall
  const [activeTab, setActiveTab] = useState<'scores' | 'issues' | 'insights' | 'actions'>('scores')

  const allIssues = DIMS.flatMap(d => results.scores[d.key]?.issues ?? [])
    .sort((a, b) => {
      const order = { critical: 0, high: 1, medium: 2, low: 3, info: 4 }
      return (order[a.severity] ?? 4) - (order[b.severity] ?? 4)
    })

  const actionPlan = results.ai_insights?.action_plan ?? []

  return (
    <div className="space-y-8">
      {/* Overall score header */}
      <div className="bg-bg-surface rounded-2xl border border-border-subtle p-6 md:p-8">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 mb-6">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <span className="eyebrow">Analysis Complete</span>
              {results.cached && (
                <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-blue-500/15 text-blue-400 border border-blue-500/30">Cached</span>
              )}
            </div>
            <h2 className="font-display text-2xl font-bold text-text-primary">{results.url}</h2>
            <p className="font-mono text-xs text-text-tertiary mt-1">{results.pages_crawled} pages crawled · {(results.crawl_duration_ms / 1000).toFixed(1)}s</p>
          </div>
          {/* Export buttons */}
          <div className="flex gap-2 shrink-0">
            <a
              href={analysisApi.reportJsonUrl(jobId)}
              download
              className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border-subtle text-text-secondary hover:border-accent-primary hover:text-accent-primary transition-colors font-mono text-xs"
            >
              <FileJson size={14} /> JSON
            </a>
            <a
              href={analysisApi.reportPdfUrl(jobId)}
              target="_blank"
              rel="noreferrer"
              className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border-subtle text-text-secondary hover:border-accent-primary hover:text-accent-primary transition-colors font-mono text-xs"
            >
              <FileText size={14} /> PDF
            </a>
          </div>
        </div>

        {/* Overall score */}
        <div className="flex items-center gap-6 p-4 bg-bg-void rounded-xl border border-border-subtle">
          <div className="flex items-baseline gap-2">
            <span className="font-mono text-6xl font-bold" style={{ color: scoreColor(overall.score) }}>
              {overall.score}
            </span>
            <span className="font-mono text-xl text-text-tertiary">/100</span>
          </div>
          <div>
            <p className="font-mono text-2xl font-bold" style={{ color: scoreColor(overall.score) }}>{overall.grade}</p>
            <p className="font-body text-sm text-text-secondary">{overall.label}</p>
          </div>
        </div>
      </div>

      {/* 5 dimension scores */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {DIMS.map(d => (
          <ScoreTile
            key={d.key}
            label={d.label}
            score={results.scores[d.key]?.score ?? 0}
            grade={results.scores[d.key]?.grade ?? 'N/A'}
            color={scoreColor(results.scores[d.key]?.score ?? 0)}
            icon={d.icon}
            animate
          />
        ))}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-bg-surface rounded-xl p-1 w-fit border border-border-subtle overflow-x-auto">
        {(['scores', 'issues', 'insights', 'actions'] as const).map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 rounded-lg font-mono text-xs uppercase tracking-wider transition-colors whitespace-nowrap ${activeTab === tab ? 'bg-accent-primary text-bg-void' : 'text-text-secondary hover:text-text-primary'}`}
          >
            {tab === 'scores' ? 'Breakdown' : tab === 'insights' ? 'AI Insights' : tab === 'actions' ? 'Action Plan' : 'All Issues'}
          </button>
        ))}
      </div>

      {/* Tab content */}
      {activeTab === 'scores' && (
        <div className="space-y-3">
          {DIMS.map(d => (
            <DimensionPanel key={d.key} dim={results.scores[d.key]} label={d.label} />
          ))}
        </div>
      )}

      {activeTab === 'issues' && (
        <div className="space-y-3">
          <div className="flex items-center gap-3 pb-2">
            <span className="font-mono text-xs text-text-tertiary">{allIssues.length} issues found</span>
            <span className="font-mono text-xs text-red-400">
              {allIssues.filter(i => i.severity === 'critical').length} critical
            </span>
            <span className="font-mono text-xs text-orange-400">
              {allIssues.filter(i => i.severity === 'high').length} high
            </span>
          </div>
          {allIssues.map(issue => <IssueRow key={issue.id} issue={issue} />)}
        </div>
      )}

      {activeTab === 'insights' && (
        <div className="space-y-6">
          {technicalInsights || results.ai_insights?.technical_narrative ? (
            <div className="bg-bg-surface rounded-xl border border-border-subtle p-6">
              <div className="flex items-center gap-2 mb-4">
                <Zap size={14} className="text-accent-primary" />
                <h3 className="font-display font-semibold text-text-primary">Technical & AI Search Insights</h3>
              </div>
              <AIMarkdown text={technicalInsights || results.ai_insights?.technical_narrative || ''} />
            </div>
          ) : null}
          {contentInsights || results.ai_insights?.content_narrative ? (
            <div className="bg-bg-surface rounded-xl border border-border-subtle p-6">
              <div className="flex items-center gap-2 mb-4">
                <BookOpen size={14} className="text-accent-primary" />
                <h3 className="font-display font-semibold text-text-primary">Content & E-E-A-T Insights</h3>
              </div>
              <AIMarkdown text={contentInsights || results.ai_insights?.content_narrative || ''} />
            </div>
          ) : null}
          {!technicalInsights && !results.ai_insights && (
            <div className="text-center py-12 text-text-tertiary font-mono text-sm">
              AI insights were not included in this analysis. Re-run with AI insights enabled.
            </div>
          )}
        </div>
      )}

      {activeTab === 'actions' && (
        <div className="space-y-3">
          {actionPlan.length === 0 ? (
            <div className="text-center py-12 text-text-tertiary font-mono text-sm">No action plan available.</div>
          ) : (
            actionPlan.map((item, i) => (
              <div key={i} className="bg-bg-surface border border-border-subtle rounded-xl p-4 space-y-2">
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="font-mono text-xs text-text-tertiary">#{item.priority}</span>
                  <span className={`font-mono text-[10px] px-2 py-0.5 rounded-full border ${
                    item.impact === 'high' ? 'bg-red-500/15 text-red-400 border-red-500/30' :
                    item.impact === 'medium' ? 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30' :
                    'bg-gray-500/15 text-gray-400 border-gray-500/30'
                  }`}>Impact: {item.impact}</span>
                  <span className={`font-mono text-[10px] px-2 py-0.5 rounded-full border ${
                    item.effort === 'low' ? 'bg-green-500/15 text-green-400 border-green-500/30' :
                    item.effort === 'medium' ? 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30' :
                    'bg-red-500/15 text-red-400 border-red-500/30'
                  }`}>Effort: {item.effort}</span>
                  <span className="font-mono text-[10px] px-2 py-0.5 rounded-full bg-bg-void text-text-tertiary border border-border-subtle">{item.category}</span>
                </div>
                <p className="font-display font-semibold text-text-primary">{item.title}</p>
                <p className="font-body text-sm text-text-secondary">{item.description}</p>
                {item.code_example && (
                  <pre className="bg-bg-void border border-border-subtle rounded-lg p-3 font-mono text-xs text-text-secondary overflow-x-auto whitespace-pre-wrap mt-2">
                    {item.code_example}
                  </pre>
                )}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}

/* ─── Live Status Feed (during analysis) ─── */
function LiveFeed({ stage, pagesFound, issuesFound, scoresReady, technicalInsights, contentInsights }: {
  stage: AnalysisStage
  pagesFound: number
  issuesFound: number
  scoresReady: Record<string, number>
  technicalInsights: string
  contentInsights: string
}) {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4 text-center">
          <p className="font-mono text-2xl font-bold text-accent-primary">{pagesFound}</p>
          <p className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider mt-1">Pages</p>
        </div>
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4 text-center">
          <p className="font-mono text-2xl font-bold text-status-warning">{issuesFound}</p>
          <p className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider mt-1">Issues</p>
        </div>
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4 text-center">
          <p className="font-mono text-2xl font-bold text-status-success">{Object.keys(scoresReady).length}</p>
          <p className="font-mono text-[10px] text-text-tertiary uppercase tracking-wider mt-1">Scores</p>
        </div>
      </div>

      {Object.entries(scoresReady).length > 0 && (
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4 space-y-3">
          <p className="font-mono text-xs text-text-tertiary uppercase tracking-wider">Scores ready</p>
          <div className="space-y-2">
            {Object.entries(scoresReady).map(([dim, score]) => (
              <div key={dim} className="flex items-center gap-3">
                <span className="font-mono text-xs text-text-secondary w-36 shrink-0">
                  {dim.replace(/_/g, ' ')}
                </span>
                <div className="flex-1 h-1 bg-border-subtle rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-700"
                    style={{ width: `${score}%`, background: 'linear-gradient(90deg, #00D4FF, #C9F31D)' }}
                  />
                </div>
                <span className="font-mono text-xs font-bold" style={{ color: scoreColor(score) }}>{score}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {(technicalInsights || contentInsights) && (
        <div className="bg-bg-surface border border-border-subtle rounded-xl p-4">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-2 h-2 rounded-full bg-accent-primary animate-pulse" />
            <p className="font-mono text-xs text-accent-primary uppercase tracking-wider">AI generating insights...</p>
          </div>
          <div className="max-h-48 overflow-y-auto">
            <AIMarkdown text={technicalInsights + contentInsights} />
          </div>
        </div>
      )}
    </div>
  )
}

/* ─── Main Analyzer Page ─── */
export default function Analyzer() {
  const [url, setUrl] = useState('')
  const [maxPages, setMaxPages] = useState(10)
  const [includeAI, setIncludeAI] = useState(true)
  const [showAdvanced, setShowAdvanced] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const { state, analyze, reset } = useAnalysis()

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = url.trim()
    if (!trimmed) return
    const withProtocol = trimmed.startsWith('http') ? trimmed : `https://${trimmed}`
    analyze({
      url: withProtocol,
      max_pages: maxPages,
      include_ai_insights: includeAI,
    })
  }

  const isRunning = ['queued', 'crawling', 'analyzing', 'scoring', 'ai_insights'].includes(state.stage)

  return (
    <div className="pt-24 pb-20 section-container max-w-[900px]">

      {/* Header */}
      <div className="mb-10 text-center">
        <span className="eyebrow block mb-4">AI-Powered Audit</span>
        <h1 className="font-display text-[clamp(32px,4vw,52px)] font-bold leading-[1.1] tracking-[-0.02em] text-text-primary mb-4">
          Analyze Any Website
        </h1>
        <p className="font-body text-lg text-text-secondary max-w-xl mx-auto">
          Enter a URL and get a comprehensive AI-search readiness audit across 5 dimensions in seconds.
        </p>
      </div>

      {/* Input form */}
      {state.stage === 'idle' || state.stage === 'failed' ? (
        <div className="bg-bg-surface border border-border-subtle rounded-2xl p-6 mb-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="flex gap-3">
              <div className="relative flex-1">
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-text-tertiary" size={16} />
                <input
                  ref={inputRef}
                  type="text"
                  value={url}
                  onChange={e => setUrl(e.target.value)}
                  placeholder="https://yourwebsite.com"
                  className="w-full bg-bg-void border border-border-subtle rounded-xl pl-11 pr-4 py-3.5 font-mono text-sm text-text-primary placeholder-text-tertiary focus:outline-none focus:border-accent-primary transition-colors"
                  disabled={isRunning}
                />
              </div>
              <button
                type="submit"
                disabled={isRunning || !url.trim()}
                className="btn-primary whitespace-nowrap disabled:opacity-50 disabled:cursor-not-allowed disabled:scale-100 px-6"
              >
                Scan Site
              </button>
            </div>

            {/* Advanced toggle */}
            <button
              type="button"
              onClick={() => setShowAdvanced(o => !o)}
              className="flex items-center gap-1 font-mono text-xs text-text-tertiary hover:text-text-secondary transition-colors"
            >
              {showAdvanced ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
              Advanced options
            </button>

            {showAdvanced && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-border-subtle">
                <div>
                  <label className="font-mono text-xs text-text-tertiary block mb-2">Max pages to crawl: {maxPages}</label>
                  <input
                    type="range" min={1} max={50} value={maxPages}
                    onChange={e => setMaxPages(Number(e.target.value))}
                    className="w-full accent-accent-primary"
                  />
                  <div className="flex justify-between font-mono text-[10px] text-text-tertiary mt-1">
                    <span>1 (fast)</span><span>50 (thorough)</span>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <input
                    type="checkbox" id="ai-toggle" checked={includeAI}
                    onChange={e => setIncludeAI(e.target.checked)}
                    className="mt-1 accent-accent-primary"
                  />
                  <label htmlFor="ai-toggle" className="cursor-pointer">
                    <p className="font-mono text-xs text-text-secondary">AI Insights (Claude)</p>
                    <p className="font-mono text-[10px] text-text-tertiary">Detailed recommendations powered by Claude AI</p>
                  </label>
                </div>
              </div>
            )}
          </form>

          {state.stage === 'failed' && state.error && (
            <div className="mt-4 flex items-start gap-3 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
              <XCircle size={16} className="text-red-400 shrink-0 mt-0.5" />
              <p className="font-mono text-xs text-red-400">{state.error}</p>
            </div>
          )}
        </div>
      ) : (
        /* During analysis: show cancel + form summary */
        <div className="bg-bg-surface border border-border-subtle rounded-2xl p-6 mb-8 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-mono text-xs text-text-tertiary mb-1">Analyzing</p>
              <p className="font-mono text-sm text-text-primary truncate max-w-[500px]">{state.jobId ? url || 'URL submitted' : url}</p>
            </div>
            {state.stage !== 'complete' && (
              <button
                onClick={reset}
                className="font-mono text-xs text-text-tertiary hover:text-text-secondary px-3 py-1.5 border border-border-subtle rounded-lg transition-colors"
              >
                Cancel
              </button>
            )}
            {state.stage === 'complete' && (
              <button
                onClick={reset}
                className="font-mono text-xs text-accent-primary px-3 py-1.5 border border-accent-primary/30 rounded-lg hover:bg-accent-primary/10 transition-colors"
              >
                New Scan
              </button>
            )}
          </div>
          <ProgressBar progress={state.progress} stage={state.stage} />
        </div>
      )}

      {/* Live feed during analysis */}
      {isRunning && (
        <LiveFeed
          stage={state.stage}
          pagesFound={state.pagesFound}
          issuesFound={state.issuesFound}
          scoresReady={state.scoresReady}
          technicalInsights={state.technicalInsights}
          contentInsights={state.contentInsights}
        />
      )}

      {/* Results */}
      {state.stage === 'complete' && state.results && state.jobId && (
        <ResultsView
          results={state.results}
          jobId={state.jobId}
          technicalInsights={state.technicalInsights}
          contentInsights={state.contentInsights}
        />
      )}

      {/* Empty state */}
      {state.stage === 'idle' && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-4">
          {[
            { icon: Shield, label: 'Technical SEO', desc: 'Meta tags, headings, links, sitemaps' },
            { icon: Zap, label: 'AI Readiness', desc: 'Schema.org, EEAT, FAQ patterns' },
            { icon: BarChart3, label: 'Performance', desc: 'Core Web Vitals via PageSpeed API' },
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
