import { useState, useEffect } from 'react'
import type { TaskResponse } from '../lib/types'
import * as api from '../lib/api'
import { AudioPlayer } from '../components/AudioPlayer'

export default function History() {
  const [tasks, setTasks] = useState<TaskResponse[]>([])
  const [loading, setLoading] = useState(true)
  const [playingId, setPlayingId] = useState<string | null>(null)

  const refresh = async () => {
    try {
      setLoading(true)
      const data = await api.listTasks()
      setTasks(data)
    } catch {} finally {
      setLoading(false)
    }
  }

  useEffect(() => { refresh() }, [])

  const handleDelete = async (id: string) => {
    if (!confirm('确定删除此任务？')) return
    try {
      await api.deleteTask(id)
      setTasks(ts => ts.filter(t => t.id !== id))
    } catch {}
  }

  const statusLabel: Record<string, { text: string; cls: string }> = {
    completed: { text: '完成', cls: 'bg-success/10 text-success' },
    processing: { text: '合成中', cls: 'bg-accent/10 text-accent' },
    pending: { text: '队列中', cls: 'bg-warning/10 text-warning' },
    failed: { text: '失败', cls: 'bg-error/10 text-error' },
    cancelled: { text: '已取消', cls: 'bg-bg-tertiary text-text-tertiary' },
  }

  return (
    <div className="max-w-3xl mx-auto px-6 py-16">
      <p className="text-xs tracking-[0.2em] uppercase text-text-secondary mb-3 font-mono">History</p>
      <h1 className="font-display text-4xl font-bold mb-3">历史记录</h1>
      <p className="text-text-secondary text-lg mb-12">查看和管理合成任务</p>

      {loading && <p className="text-text-tertiary text-sm">加载中...</p>}

      {!loading && tasks.length === 0 && (
        <p className="text-text-tertiary">暂无任务记录</p>
      )}

      <div className="space-y-3">
        {tasks.map(t => {
          const s = statusLabel[t.status] || statusLabel.pending
          return (
            <div key={t.id} className="p-4 rounded-lg border border-border bg-bg-secondary">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className={`text-xs px-1.5 py-0.5 rounded ${s.cls}`}>{s.text}</span>
                  <span className="text-sm font-mono text-text-tertiary">{t.id.slice(0, 8)}</span>
                </div>
                <div className="flex gap-2">
                  {t.status === 'completed' && (
                    <>
                      <button
                        onClick={() => setPlayingId(playingId === t.id ? null : t.id)}
                        className="text-xs px-2 py-1 rounded border border-border hover:bg-bg-tertiary transition-colors"
                      >
                        {playingId === t.id ? '收起' : '播放'}
                      </button>
                      <a
                        href={api.getTaskAudioUrl(t.id)}
                        download
                        className="text-xs px-2 py-1 rounded border border-accent text-accent hover:bg-accent/5 transition-colors"
                      >
                        下载
                      </a>
                    </>
                  )}
                  <button
                    onClick={() => handleDelete(t.id)}
                    className="text-xs px-2 py-1 rounded border border-error/30 text-error hover:bg-error/5 transition-colors"
                  >
                    删除
                  </button>
                </div>
              </div>
              <div className="text-xs text-text-tertiary flex gap-4 font-mono">
                <span>{t.model}</span>
                <span>{t.voice}</span>
                <span>{t.completed_chunks}/{t.total_chunks} 段</span>
                {t.duration && <span>{Math.round(t.duration)}s</span>}
                <span>{new Date(t.created_at).toLocaleString()}</span>
              </div>
              {playingId === t.id && t.status === 'completed' && (
                <div className="mt-3">
                  <AudioPlayer taskId={t.id} />
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
