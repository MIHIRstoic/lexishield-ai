import type { AnalysisResult, Contract, RiskCategory } from '../types/api'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export class ApiError extends Error {
  public readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init)
  if (response.status === 204) return undefined as T

  const body: unknown = await response.json().catch(() => ({
    detail: response.statusText || 'The request failed.',
  }))
  if (!response.ok) {
    const detail =
      typeof body === 'object' && body !== null && 'detail' in body
        ? body.detail
        : body
    const message =
      typeof detail === 'string'
        ? detail
        : typeof detail === 'object' && detail !== null
          ? Object.values(detail).filter(Boolean).join(' ')
          : 'The request failed.'
    throw new ApiError(message || 'The request failed.', response.status)
  }
  return body as T
}

export async function uploadContract(file: File): Promise<Contract> {
  const form = new FormData()
  form.append('file', file)
  return request<Contract>('/contracts/upload', { method: 'POST', body: form })
}

export async function analyzePdf(file: File): Promise<AnalysisResult> {
  const form = new FormData()
  form.append('file', file)
  return request<AnalysisResult>('/analyze', { method: 'POST', body: form })
}

export function getContracts(skip = 0, limit = 100): Promise<Contract[]> {
  return request<Contract[]>(`/contracts?skip=${skip}&limit=${limit}`)
}

export function getContractReport(id: number | string): Promise<Contract> {
  return request<Contract>(`/contracts/${encodeURIComponent(id)}/report`)
}

export function getRiskCategories(): Promise<RiskCategory[]> {
  return request<RiskCategory[]>('/risk/categories')
}

export function getDownloadUrl(id: number | string): string {
  return `${API_BASE_URL}/download/${encodeURIComponent(id)}`
}

export function getHealth(): Promise<{ status: string; classifier: string }> {
  return request('/health')
}
