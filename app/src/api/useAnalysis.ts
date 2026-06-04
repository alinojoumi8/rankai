import { useState, useRef, useCallback } from 'react'
import { analysisApi, type SubmitAnalysisParams } from './analysis'
import type { AnalysisResults, JobStatus, SSEEventData } from './types'

export type AnalysisStage =
  | 'idle'
  | 'queued'
  | 'crawling'
  | 'analyzing'
  | 'scoring'
  | 'ai_insights'
  | 'complete'
  | 'failed'

export interface AnalysisState {
  stage: AnalysisStage
  progress: number
  stageMessage: string
  pagesFound: number
  issuesFound: number
  scoresReady: Record<string, number>
  technicalInsights: string
  contentInsights: string
  results: AnalysisResults | null
  error: string | null
  jobId: string | null
}

const INITIAL_STATE: AnalysisState = {
  stage: 'idle',
  progress: 0,
  stageMessage: '',
  pagesFound: 0,
  issuesFound: 0,
  scoresReady: {},
  technicalInsights: '',
  contentInsights: '',
  results: null,
  error: null,
  jobId: null,
}

export function useAnalysis() {
  const [state, setState] = useState<AnalysisState>(INITIAL_STATE)
  const esRef = useRef<EventSource | null>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const reset = useCallback(() => {
    esRef.current?.close()
    if (pollRef.current) clearInterval(pollRef.current)
    setState(INITIAL_STATE)
  }, [])

  const _startSSE = useCallback((jobId: string) => {
    const url = analysisApi.streamUrl(jobId)
    const es = new EventSource(url)
    esRef.current = es

    const handleEvent = (raw: MessageEvent) => {
      try {
        const event: SSEEventData = JSON.parse(raw.data)
        const d = event.data

        setState(prev => {
          const next = { ...prev }

          if (d.progress !== undefined) next.progress = d.progress
          if (d.stage) next.stage = d.stage as AnalysisStage
          if (d.message) next.stageMessage = d.message

          return next
        })
      } catch {
        /* ignore parse errors */
      }
    }

    es.addEventListener('stage_start', handleEvent)
    es.addEventListener('stage_end', handleEvent)
    es.addEventListener('progress', handleEvent)

    es.addEventListener('page_crawled', (raw: MessageEvent) => {
      setState(prev => ({ ...prev, pagesFound: prev.pagesFound + 1 }))
    })

    es.addEventListener('issue_found', (raw: MessageEvent) => {
      setState(prev => ({ ...prev, issuesFound: prev.issuesFound + 1 }))
    })

    es.addEventListener('score_ready', (raw: MessageEvent) => {
      try {
        const event: SSEEventData = JSON.parse(raw.data)
        const d = event.data
        if (d.dimension && d.score !== undefined) {
          setState(prev => ({
            ...prev,
            progress: d.progress ?? prev.progress,
            scoresReady: { ...prev.scoresReady, [d.dimension!]: d.score! },
          }))
        }
        if (d.scores) {
          setState(prev => ({
            ...prev,
            scoresReady: { ...prev.scoresReady, ...d.scores },
          }))
        }
      } catch { /* */ }
    })

    es.addEventListener('ai_chunk', (raw: MessageEvent) => {
      try {
        const event: SSEEventData = JSON.parse(raw.data)
        const { section, chunk } = event.data
        if (!chunk) return
        if (section === 'technical') {
          setState(prev => ({ ...prev, technicalInsights: prev.technicalInsights + chunk }))
        } else if (section === 'content') {
          setState(prev => ({ ...prev, contentInsights: prev.contentInsights + chunk }))
        }
      } catch { /* */ }
    })

    es.addEventListener('complete', async (raw: MessageEvent) => {
      es.close()
      // Fetch full results
      try {
        const job = await analysisApi.getJob(jobId)
        setState(prev => ({
          ...prev,
          stage: 'complete',
          progress: 100,
          stageMessage: 'Analysis complete',
          results: job.results ?? null,
        }))
      } catch {
        setState(prev => ({ ...prev, stage: 'complete', progress: 100 }))
      }
    })

    es.addEventListener('error', (raw: MessageEvent) => {
      try {
        const event: SSEEventData = JSON.parse(raw.data)
        setState(prev => ({
          ...prev,
          stage: 'failed',
          error: event.data.error ?? 'Analysis failed',
        }))
      } catch { /* */ }
      es.close()
    })

    es.onerror = () => {
      // SSE connection error — fall back to polling
      es.close()
      _startPolling(jobId)
    }
  }, [])

  const _startPolling = useCallback((jobId: string) => {
    if (pollRef.current) clearInterval(pollRef.current)
    pollRef.current = setInterval(async () => {
      try {
        const job = await analysisApi.getJob(jobId)
        setState(prev => ({
          ...prev,
          stage: job.status as AnalysisStage,
          progress: job.progress,
          results: job.results ?? prev.results,
        }))
        if (job.status === 'complete' || job.status === 'failed') {
          clearInterval(pollRef.current!)
        }
      } catch { /* */ }
    }, 2000)
  }, [])

  const analyze = useCallback(async (params: SubmitAnalysisParams) => {
    reset()
    setState(prev => ({ ...prev, stage: 'queued', stageMessage: 'Submitting analysis...' }))

    try {
      const job = await analysisApi.submit(params)
      setState(prev => ({
        ...prev,
        jobId: job.job_id,
        stage: 'queued',
        stageMessage: 'Analysis queued...',
      }))
      _startSSE(job.job_id)
    } catch (err) {
      setState(prev => ({
        ...prev,
        stage: 'failed',
        error: err instanceof Error ? err.message : 'Failed to submit analysis',
      }))
    }
  }, [reset, _startSSE])

  return { state, analyze, reset }
}
