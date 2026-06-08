import { useState, useEffect } from 'react'
import type { Provider, CreateTaskRequest, TaskResponse, Voice, SSEProgressEvent, SSETaskCompletedEvent, SSETaskFailedEvent } from '../lib/types'
import { STYLE_PRESETS } from '../lib/types'
import * as api from '../lib/api'
import { useSSE } from '../hooks/useSSE'
import { useProviders } from '../hooks/useProviders'
import { ProgressBar } from '../components/ProgressBar'
import { AudioPlayer } from '../components/AudioPlayer'
import { FileUpload } from '../components/FileUpload'

export default function QuickMode() {
  const { providers, loading: providersLoading } = useProviders()

  // Form state
  const [text, setText] = useState('')
  const [inputType, setInputType] = useState<'text' | 'markdown'>('text')
  const [selectedProvider, setSelectedProvider] = useState<Provider | null>(null)
  const [selectedModel, setSelectedModel] = useState('')
  const [selectedVoice, setSelectedVoice] = useState('')
  const [selectedPreset, setSelectedPreset] = useState(STYLE_PRESETS[0])
  const [voices, setVoices] = useState<Voice[]>([])

  // Task state
  const [task, setTask] = useState<TaskResponse | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [progress, setProgress] = useState<SSEProgressEvent | null>(null)

  // Voice preview state
  const [previewingVoice, setPreviewingVoice] = useState<string | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)

  // SSE
  const [sseEnabled, setSseEnabled] = useState(false)
  const sse = useSSE(task ? api.getTaskSSEUrl(task.id) : null, sseEnabled)

  // Auto-select first provider
  useEffect(() => {
    if (providers.length > 0 && !selectedProvider) {
      const def = providers.find(p => p.is_default) || providers[0]
      setSelectedProvider(def)
      const model = def.models.find(m => m === 'mimo-v2.5-tts') || def.models[0] || ''
      setSelectedModel(model)
    }
  }, [providers, selectedProvider])

  // Fetch voices when provider or model changes
  useEffect(() => {
    if (!selectedProvider) return
    const providerId = selectedProvider.id
    api.listVoices(providerId, selectedModel).then(vs => {
      setVoices(vs)
      // Auto-select voice if current selection is invalid
      if (vs.length > 0 && !vs.find(v => v.id === selectedVoice)) {
        const preferred = vs.find(v => v.id === '苏打') || vs[0]
        setSelectedVoice(preferred.id)
      }
    }).catch(() => setVoices([]))
  }, [selectedProvider, selectedModel])

  // SSE event handlers
  useEffect(() => {
    if (!sseEnabled) return
    sse.on('progress', (e: MessageEvent) => {
      setProgress(JSON.parse(e.data))
    })
    sse.on('task_completed', (e: MessageEvent) => {
      const d: SSETaskCompletedEvent = JSON.parse(e.data)
      setTask(prev => prev ? { ...prev, status: 'completed', duration: d.duration, output_path: d.output } : null)
      setSseEnabled(false)
    })
    sse.on('task_failed', (e: MessageEvent) => {
      const d: SSETaskFailedEvent = JSON.parse(e.data)
      setTask(prev => prev ? { ...prev, status: 'failed', error_message: d.error } : null)
      setSseEnabled(false)
    })
  }, [sseEnabled, sse])

  // Poll task status when completed
  useEffect(() => {
    if (task?.status === 'completed') {
      api.getTask(task.id).then(setTask).catch(() => {})
    }
  }, [task?.status, task?.id])

  const charCount = text.length
  const estimatedMinutes = Math.ceil(charCount / 250)

  const handleSubmit = async () => {
    if (!text.trim() || !selectedProvider || !selectedVoice) return
    setIsSubmitting(true)
    setError(null)
    setProgress(null)
    try {
      const req: CreateTaskRequest = {
        text: text.trim(),
        provider_id: selectedProvider.id,
        model: selectedModel,
        voice: selectedVoice,
        input_type: inputType,
        output_format: 'wav',
        style_config: {
          user_prompt: selectedPreset.user_prompt,
          style_tag: selectedPreset.style_tag,
          chunk_pause: 1.0,
          section_pause: 2.0,
        },
      }
      const newTask = await api.createTask(req)
      setTask(newTask)
      setSseEnabled(true)
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to create task')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleCancel = async () => {
    if (!task) return
    try {
      await api.cancelTask(task.id)
      setTask(prev => prev ? { ...prev, status: 'cancelled' } : null)
      setSseEnabled(false)
    } catch {}
  }

  const handleNew = () => {
    setTask(null)
    setProgress(null)
    setError(null)
    setSseEnabled(false)
  }

  const handlePreviewVoice = async (voiceId: string) => {
    if (previewingVoice) return
    // 清理旧的预览
    if (previewUrl) { URL.revokeObjectURL(previewUrl); setPreviewUrl(null) }
    setPreviewingVoice(voiceId)
    try {
      const blob = await api.previewVoice(voiceId, selectedProvider?.id || 'mimo')
      const url = URL.createObjectURL(blob)
      setPreviewUrl(url)
    } catch (e) {
      setError(`试听失败: ${e instanceof Error ? e.message : 'unknown'}`)
    } finally {
      setPreviewingVoice(null)
    }
  }

  const handleProviderChange = (providerId: string) => {
    const p = providers.find(pr => pr.id === providerId)
    if (!p) return
    setSelectedProvider(p)
    const model = p.models.find(m => m === 'mimo-v2.5-tts') || p.models[0] || ''
    setSelectedModel(model)
    // voices will be fetched by useEffect
  }

  const handleModelChange = (model: string) => {
    setSelectedModel(model)
    // voices will be fetched by useEffect
  }

  const isRunning = task?.status === 'processing' || task?.status === 'pending'
  const isDone = task?.status === 'completed'
  const isFailed = task?.status === 'failed'

  return (
    <div className="max-w-3xl mx-auto px-6 py-16">
      {/* Header */}
      <p className="text-xs tracking-[0.2em] uppercase text-text-secondary mb-3 font-mono">Quick Mode</p>
      <h1 className="font-display text-4xl font-bold mb-3">将文本转为自然语音</h1>
      <p className="text-text-secondary text-lg mb-12">粘贴文本或上传文件，选音色，一键生成音频</p>

      {/* Text Input */}
      <section className="mb-10">
        <div className="flex items-center gap-2 mb-3">
          <FileUpload
            onUploaded={(md, _fname, itype) => {
              setText(md)
              setInputType(itype === 'markdown' ? 'markdown' : 'text')
            }}
            currentText={text}
            disabled={!!task}
          />
          <span className="text-xs text-text-tertiary">或手动输入：</span>
          {(['text', 'markdown'] as const).map(t => (
            <button
              key={t}
              onClick={() => setInputType(t)}
              className={`px-3 py-1.5 text-sm rounded-md border transition-colors ${
                inputType === t
                  ? 'bg-accent text-white border-accent'
                  : 'bg-bg-secondary border-border text-text-secondary hover:border-text-tertiary'
              }`}
            >
              {t === 'text' ? '📝 纯文本' : '📋 Markdown'}
            </button>
          ))}
        </div>
        <textarea
          className="w-full h-56 p-4 rounded-lg border border-border bg-bg-secondary text-text-primary
                     placeholder:text-text-tertiary focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/20
                     resize-none transition-colors font-body"
          placeholder="在此粘贴文本..."
          value={text}
          onChange={e => setText(e.target.value)}
          disabled={!!task}
        />
        <p className="text-sm text-text-tertiary mt-2 font-mono">
          {charCount.toLocaleString()} 字 · 预估 {estimatedMinutes} 分钟
        </p>
      </section>

      {/* Settings */}
      <section className="mb-10 p-6 rounded-lg border border-border bg-bg-secondary">
        <div className="space-y-4">
          {/* Provider */}
          <div className="flex items-center gap-4">
            <label className="text-sm text-text-secondary w-20 shrink-0">Provider</label>
            <select
              className="flex-1 p-2 rounded-md border border-border bg-bg-primary text-text-primary focus:outline-none focus:border-accent"
              value={selectedProvider?.id || ''}
              onChange={e => handleProviderChange(e.target.value)}
              disabled={!!task || providersLoading}
            >
              {providers.map(p => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>

          {/* Model */}
          <div className="flex items-center gap-4">
            <label className="text-sm text-text-secondary w-20 shrink-0">模型</label>
            <select
              className="flex-1 p-2 rounded-md border border-border bg-bg-primary text-text-primary focus:outline-none focus:border-accent font-mono text-sm"
              value={selectedModel}
              onChange={e => handleModelChange(e.target.value)}
              disabled={!!task}
            >
              {(selectedProvider?.models || []).map(m => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>

          {/* Voice */}
          <div className="flex items-center gap-4">
            <label className="text-sm text-text-secondary w-20 shrink-0">音色</label>
            <select
              className="flex-1 p-2 rounded-md border border-border bg-bg-primary text-text-primary focus:outline-none focus:border-accent"
              value={selectedVoice}
              onChange={e => setSelectedVoice(e.target.value)}
              disabled={!!task}
            >
              {voices.map(v => (
                <option key={v.id} value={v.id}>
                  {v.name} ({v.gender === 'male' ? '男' : v.gender === 'female' ? '女' : '中性'})
                </option>
              ))}
            </select>
            <button
              onClick={() => handlePreviewVoice(selectedVoice)}
              disabled={!!task || !selectedVoice || !!previewingVoice}
              className="px-3 py-2 rounded-md border border-border text-sm text-text-secondary hover:bg-bg-tertiary transition-colors disabled:opacity-50 shrink-0"
              title="试听音色"
            >
              {previewingVoice ? '⏳' : '🔊'}
            </button>
          </div>
          {previewUrl && (
            <div className="flex items-center gap-2 pl-24">
              <audio controls src={previewUrl} className="h-8 flex-1" />
              <button
                onClick={() => { URL.revokeObjectURL(previewUrl); setPreviewUrl(null) }}
                className="text-xs text-text-tertiary hover:text-text-secondary"
              >✕ 关闭</button>
            </div>
          )}

          {/* Style Presets */}
          <div>
            <label className="text-sm text-text-secondary block mb-2">风格预设</label>
            <div className="flex flex-wrap gap-2">
              {STYLE_PRESETS.map(preset => (
                <button
                  key={preset.id}
                  onClick={() => setSelectedPreset(preset)}
                  disabled={!!task}
                  className={`px-3 py-1.5 text-sm rounded-md border transition-colors ${
                    selectedPreset.id === preset.id
                      ? 'bg-accent text-white border-accent'
                      : 'bg-bg-primary border-border text-text-secondary hover:border-text-tertiary'
                  }`}
                >
                  {preset.name_zh}
                </button>
              ))}
            </div>
            <p className="text-xs text-text-tertiary mt-1.5">{selectedPreset.description}</p>
          </div>
        </div>
      </section>

      {/* Action / Progress / Result */}
      <section>
        {error && (
          <div className="mb-4 p-3 rounded-md border border-error/30 bg-error/5 text-error text-sm">
            {error}
          </div>
        )}

        {!task && (
          <button
            onClick={handleSubmit}
            disabled={!text.trim() || isSubmitting}
            className="w-full py-3 rounded-lg bg-accent text-white font-medium text-lg
                       hover:bg-accent-hover disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isSubmitting ? '提交中...' : '▶ 开始合成'}
          </button>
        )}

        {isRunning && progress && (
          <div className="space-y-3">
            <ProgressBar current={progress.chunk} total={progress.total} percent={progress.percent} preview={progress.preview} />
            <button onClick={handleCancel} className="w-full py-2 rounded-lg border border-error text-error text-sm hover:bg-error/5 transition-colors">
              取消
            </button>
          </div>
        )}

        {isDone && task && (
          <div className="space-y-4">
            <div className="p-4 rounded-lg border border-success/30 bg-success/5">
              <p className="text-success font-medium">✓ 合成完成</p>
              <p className="text-sm text-text-secondary mt-1 font-mono">
                耗时 {task.duration ? Math.round(task.duration) : '—'} 秒
              </p>
            </div>
            <AudioPlayer taskId={task.id} />
            <button onClick={handleNew} className="w-full py-2 rounded-lg border border-border text-text-secondary text-sm hover:bg-bg-tertiary transition-colors">
              新任务
            </button>
          </div>
        )}

        {isFailed && task && (
          <div className="space-y-4">
            <div className="p-4 rounded-lg border border-error/30 bg-error/5">
              <p className="text-error font-medium">✗ 合成失败</p>
              <p className="text-sm text-text-secondary mt-1">{task.error_message}</p>
            </div>
            <button onClick={handleNew} className="w-full py-2 rounded-lg border border-border text-text-secondary text-sm hover:bg-bg-tertiary transition-colors">
              重试
            </button>
          </div>
        )}
      </section>
    </div>
  )
}
