import { useState } from 'react'
import type { Provider } from '../lib/types'
import { useProviders } from '../hooks/useProviders'
import * as api from '../lib/api'

export default function Settings() {
  const { providers, loading, refresh } = useProviders()
  const [showAdd, setShowAdd] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [form, setForm] = useState({ name: '', endpoint: '', api_key: '', models: '' })
  const [error, setError] = useState<string | null>(null)

  const resetForm = () => {
    setForm({ name: '', endpoint: '', api_key: '', models: '' })
    setShowAdd(false)
    setEditingId(null)
    setError(null)
  }

  const handleEdit = (p: Provider) => {
    setEditingId(p.id)
    setForm({
      name: p.name,
      endpoint: p.endpoint,
      api_key: '',
      models: p.models.join(', '),
    })
    setShowAdd(true)
  }

  const handleSave = async () => {
    try {
      const data = {
        name: form.name,
        endpoint: form.endpoint,
        api_key: form.api_key || undefined,
        models: form.models.split(',').map(m => m.trim()).filter(Boolean),
      }
      if (editingId) {
        await api.updateProvider(editingId, data)
      } else {
        await api.createProvider({ ...data, type: 'custom' })
      }
      resetForm()
      refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to save provider')
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('确定删除此 Provider？')) return
    try {
      await api.deleteProvider(id)
      refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to delete provider')
    }
  }

  return (
    <div className="max-w-3xl mx-auto px-6 py-16">
      <p className="text-xs tracking-[0.2em] uppercase text-text-secondary mb-3 font-mono">Settings</p>
      <h1 className="font-display text-4xl font-bold mb-3">设置</h1>
      <p className="text-text-secondary text-lg mb-12">管理 Provider 和默认配置</p>

      {/* Provider List */}
      <section className="mb-10">
        <h2 className="font-display text-2xl font-semibold mb-4">Provider 管理</h2>

        {loading && <p className="text-text-tertiary text-sm">加载中...</p>}

        <div className="space-y-3">
          {providers.map(p => (
            <div key={p.id} className="p-4 rounded-lg border border-border bg-bg-secondary flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-medium">{p.name}</span>
                  {p.is_default && (
                    <span className="text-xs px-1.5 py-0.5 rounded bg-accent/10 text-accent">默认</span>
                  )}
                  {p.api_key_set && (
                    <span className="text-xs px-1.5 py-0.5 rounded bg-success/10 text-success">✓ Key</span>
                  )}
                </div>
                <p className="text-xs text-text-tertiary mt-1 font-mono">
                  {p.endpoint} · {p.models.length} 模型 · {p.voices.length} 音色
                </p>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => handleEdit(p)}
                  className="px-3 py-1 text-sm rounded border border-border hover:bg-bg-tertiary transition-colors"
                >
                  编辑
                </button>
                {p.id !== 'mimo' && (
                  <button
                    onClick={() => handleDelete(p.id)}
                    className="px-3 py-1 text-sm rounded border border-error/30 text-error hover:bg-error/5 transition-colors"
                  >
                    删除
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        {!showAdd && (
          <button
            onClick={() => { resetForm(); setShowAdd(true) }}
            className="mt-4 px-4 py-2 rounded-md border border-border text-sm text-text-secondary hover:bg-bg-tertiary transition-colors"
          >
            + 添加 Provider
          </button>
        )}
      </section>

      {/* Add/Edit Form */}
      {showAdd && (
        <section className="p-6 rounded-lg border border-border bg-bg-secondary mb-10">
          <h3 className="font-display text-lg font-semibold mb-4">
            {editingId ? '编辑 Provider' : '添加 Provider'}
          </h3>
          <div className="space-y-3">
            <div>
              <label className="text-sm text-text-secondary block mb-1">名称</label>
              <input
                className="w-full p-2 rounded-md border border-border bg-bg-primary text-text-primary focus:outline-none focus:border-accent"
                value={form.name}
                onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                placeholder="My TTS Provider"
              />
            </div>
            <div>
              <label className="text-sm text-text-secondary block mb-1">端点 URL</label>
              <input
                className="w-full p-2 rounded-md border border-border bg-bg-primary text-text-primary focus:outline-none focus:border-accent font-mono text-sm"
                value={form.endpoint}
                onChange={e => setForm(f => ({ ...f, endpoint: e.target.value }))}
                placeholder="https://api.example.com/v1/chat/completions"
              />
            </div>
            <div>
              <label className="text-sm text-text-secondary block mb-1">API Key</label>
              <input
                type="password"
                className="w-full p-2 rounded-md border border-border bg-bg-primary text-text-primary focus:outline-none focus:border-accent"
                value={form.api_key}
                onChange={e => setForm(f => ({ ...f, api_key: e.target.value }))}
                placeholder={editingId ? '留空则不更新' : 'sk-...'}
              />
            </div>
            <div>
              <label className="text-sm text-text-secondary block mb-1">模型（逗号分隔）</label>
              <input
                className="w-full p-2 rounded-md border border-border bg-bg-primary text-text-primary focus:outline-none focus:border-accent font-mono text-sm"
                value={form.models}
                onChange={e => setForm(f => ({ ...f, models: e.target.value }))}
                placeholder="model-a, model-b"
              />
            </div>

            {error && <p className="text-sm text-error">{error}</p>}

            <div className="flex gap-2 pt-2">
              <button
                onClick={handleSave}
                className="px-4 py-2 rounded-md bg-accent text-white text-sm hover:bg-accent-hover transition-colors"
              >
                保存
              </button>
              <button
                onClick={resetForm}
                className="px-4 py-2 rounded-md border border-border text-sm text-text-secondary hover:bg-bg-tertiary transition-colors"
              >
                取消
              </button>
            </div>
          </div>
        </section>
      )}
    </div>
  )
}
