import type {
  CreateTaskRequest,
  TaskResponse,
  Provider,
  Voice,
} from './types'

const BASE = '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || body.error || `HTTP ${res.status}`)
  }
  return res.json()
}

// ── Tasks ──

export function createTask(req: CreateTaskRequest): Promise<TaskResponse> {
  return request('/tasks', { method: 'POST', body: JSON.stringify(req) })
}

export async function listTasks(): Promise<TaskResponse[]> {
  const data = await request<{ tasks: TaskResponse[]; total: number }>('/tasks')
  return data.tasks || []
}

export function getTask(id: string): Promise<TaskResponse> {
  return request(`/tasks/${id}`)
}

export function deleteTask(id: string): Promise<void> {
  return request(`/tasks/${id}`, { method: 'DELETE' }) as Promise<void>
}

export function cancelTask(id: string): Promise<void> {
  return request(`/tasks/${id}/cancel`, { method: 'POST' }) as Promise<void>
}

export function getTaskAudioUrl(id: string): string {
  return `${BASE}/tasks/${id}/audio`
}

export function getTaskSSEUrl(id: string): string {
  return `${BASE}/tasks/${id}/progress`
}

// ── Providers ──

export function listProviders(): Promise<Provider[]> {
  return request('/providers')
}

export function createProvider(data: Partial<Provider> & { api_key?: string }): Promise<Provider> {
  return request('/providers', { method: 'POST', body: JSON.stringify(data) })
}

export function updateProvider(id: string, data: Partial<Provider> & { api_key?: string }): Promise<Provider> {
  return request(`/providers/${id}`, { method: 'PUT', body: JSON.stringify(data) })
}

export function deleteProvider(id: string): Promise<void> {
  return request(`/providers/${id}`, { method: 'DELETE' }) as Promise<void>
}

// ── Voices ──

export function listVoices(providerId?: string, model?: string): Promise<Voice[]> {
  const params = new URLSearchParams()
  if (providerId) params.set('provider_id', providerId)
  if (model) params.set('model', model)
  const q = params.toString() ? `?${params.toString()}` : ''
  return request(`/voices${q}`)
}

export function previewVoice(voiceId: string, providerId: string = 'mimo'): Promise<Blob> {
  return fetch(`${BASE}/voices/${encodeURIComponent(voiceId)}/preview?provider_id=${encodeURIComponent(providerId)}`, { method: 'POST' }).then(r => {
    if (!r.ok) throw new Error(`Preview failed: HTTP ${r.status}`)
    return r.blob()
  })
}

// ── Preview ──

export function previewText(data: {
  text: string
  provider_id: string
  model: string
  voice: string
  style_config?: { user_prompt?: string; style_tag?: string }
}): Promise<Blob> {
  return fetch(`${BASE}/preview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then(r => r.blob())
}

// ── Files ──

export interface UploadResponse {
  file_id: string
  filename: string
  input_type: string
  size_bytes: number
  markdown: string
  char_count: number
}

export async function uploadFile(file: File): Promise<UploadResponse> {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE}/files/upload`, { method: 'POST', body: form })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `Upload failed: HTTP ${res.status}`)
  }
  return res.json()
}

export function getSupportedFormats(): Promise<{ formats: string[]; max_size_mb: number }> {
  return request('/files/formats')
}

export async function exportFile(file: File): Promise<{ blob: Blob; filename: string }> {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE}/files/export`, { method: 'POST', body: form })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `Export failed: HTTP ${res.status}`)
  }
  const blob = await res.blob()
  // Extract filename from Content-Disposition header
  const cd = res.headers.get('Content-Disposition') || ''
  const match = cd.match(/filename\*=UTF-8''(.+)/)
  const filename = match ? decodeURIComponent(match[1]) : file.name.replace(/\.[^.]+$/, '.md')
  return { blob, filename }
}

// ── Config ──

export function getConfig(): Promise<Record<string, unknown>> {
  return request('/config')
}

export function updateConfig(data: Record<string, unknown>): Promise<void> {
  return request('/config', { method: 'PUT', body: JSON.stringify(data) }) as Promise<void>
}
