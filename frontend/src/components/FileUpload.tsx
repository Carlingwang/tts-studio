import { useRef, useState } from 'react'
import * as api from '../lib/api'

interface FileUploadProps {
  onUploaded: (markdown: string, filename: string, inputType: string) => void
  /** 当前文本框内容（用于导出） */
  currentText?: string
  disabled?: boolean
}

const ACCEPT = '.pdf,.docx,.doc,.pptx,.ppt,.xlsx,.xls,.html,.htm,.csv,.json,.xml,.epub,.txt,.md'

export function FileUpload({ onUploaded, currentText, disabled }: FileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [filename, setFilename] = useState<string | null>(null)

  const handleFile = async (file: File) => {
    setUploading(true)
    setError(null)
    setFilename(null)
    try {
      const result = await api.uploadFile(file)
      setFilename(result.filename)
      onUploaded(result.markdown, result.filename, result.input_type)
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : '上传失败')
    } finally {
      setUploading(false)
    }
  }

  const handleExport = () => {
    if (!currentText?.trim()) return
    // 直接把文本框内容导出为 .md 文件
    const blob = new Blob([currentText], { type: 'text/markdown; charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
      ? filename.replace(/\.[^.]+$/, '.md')
      : 'tts-studio-export.md'
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  return (
    <div className="flex items-center gap-2">
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        className="hidden"
        onChange={e => {
          const file = e.target.files?.[0]
          if (file) handleFile(file)
          e.target.value = ''
        }}
        disabled={disabled || uploading}
      />
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        disabled={disabled || uploading}
        className="px-3 py-1.5 text-sm rounded-md border border-border bg-bg-secondary text-text-secondary hover:border-text-tertiary transition-colors disabled:opacity-50"
      >
        {uploading ? '⏳ 转换中...' : '📄 上传文件'}
      </button>
      {currentText?.trim() && !uploading && (
        <button
          type="button"
          onClick={handleExport}
          disabled={disabled}
          className="px-3 py-1.5 text-sm rounded-md border border-border bg-bg-secondary text-accent hover:bg-accent/5 transition-colors disabled:opacity-50"
        >
          ⬇ 导出 .md
        </button>
      )}
      {filename && (
        <span className="text-xs text-success">✓ {filename}</span>
      )}
      {error && (
        <span className="text-xs text-error">✗ {error}</span>
      )}
    </div>
  )
}
