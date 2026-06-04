import { apiClient } from './client'
import type {
  AnalysisJobCreated,
  AnalysisResults,
  JobStatus,
} from './types'

export interface SubmitAnalysisParams {
  url: string
  max_pages?: number
  depth?: number
  include_performance?: boolean
  include_ai_insights?: boolean
}

export const analysisApi = {
  submit: (params: SubmitAnalysisParams) =>
    apiClient.post<AnalysisJobCreated>('/analyze', params),

  getJob: (jobId: string) =>
    apiClient.get<JobStatus>(`/jobs/${jobId}`),

  listJobs: (limit = 20, offset = 0) =>
    apiClient.get<{ jobs: JobStatus[]; total: number }>(`/jobs?limit=${limit}&offset=${offset}`),

  deleteJob: (jobId: string) =>
    apiClient.delete(`/jobs/${jobId}`),

  streamUrl: (jobId: string) =>
    `${apiClient.baseUrl}/stream/${jobId}`,

  reportJsonUrl: (jobId: string) =>
    `${apiClient.baseUrl}/reports/${jobId}/json`,

  reportPdfUrl: (jobId: string) =>
    `${apiClient.baseUrl}/reports/${jobId}/pdf`,
}
