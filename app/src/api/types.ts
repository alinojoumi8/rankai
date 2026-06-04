export interface IssueItem {
  id: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  category: string
  title: string
  description: string
  affected_url?: string
  recommended_fix?: string
  code_example?: string
}

export interface DimensionScore {
  score: number
  grade: string
  label: string
  issues: IssueItem[]
  highlights: string[]
}

export interface ScoreCard {
  overall: DimensionScore
  technical_seo: DimensionScore
  content_quality: DimensionScore
  ai_readiness: DimensionScore
  performance: DimensionScore
  eeat: DimensionScore
}

export interface ActionItem {
  priority: number
  impact: 'high' | 'medium' | 'low'
  effort: 'low' | 'medium' | 'high'
  category: string
  title: string
  description: string
  code_example?: string
}

export interface AIInsights {
  technical_narrative: string
  content_narrative: string
  action_plan: ActionItem[]
  generated_at: string
  model: string
}

export interface AnalysisResults {
  job_id: string
  url: string
  pages_crawled: number
  crawl_duration_ms: number
  scores: ScoreCard
  technical_seo: Record<string, unknown>
  content_quality: Record<string, unknown>
  ai_readiness: Record<string, unknown>
  performance: Record<string, unknown>
  eeat: Record<string, unknown>
  ai_insights?: AIInsights
  analyzed_at: string
  cached: boolean
}

export interface JobStatus {
  job_id: string
  url: string
  status: 'queued' | 'crawling' | 'analyzing' | 'scoring' | 'ai_insights' | 'complete' | 'failed'
  progress: number
  created_at: string
  completed_at?: string
  error?: string
  results?: AnalysisResults
  cached: boolean
  cache_age_minutes?: number
}

export interface AnalysisJobCreated {
  job_id: string
  status: string
  url: string
  estimated_seconds: number
  stream_url: string
  created_at: string
}

export interface SSEEventData {
  event: string
  job_id: string
  timestamp: string
  data: {
    stage?: string
    message?: string
    progress?: number
    url?: string
    status?: number
    severity?: string
    category?: string
    title?: string
    dimension?: string
    score?: number
    grade?: string
    scores?: Record<string, number>
    section?: string
    chunk?: string
    cached?: boolean
    error?: string
    pages_crawled?: number
  }
}
