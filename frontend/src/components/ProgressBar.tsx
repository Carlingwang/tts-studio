interface ProgressBarProps {
  current: number
  total: number
  percent: number
  preview?: string
}

export function ProgressBar({ current, total, percent, preview }: ProgressBarProps) {
  return (
    <div className="p-4 rounded-lg border border-border bg-bg-secondary">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm text-text-secondary font-mono">
          {current}/{total}
        </span>
        <span className="text-sm font-mono text-accent font-medium">
          {percent}%
        </span>
      </div>
      <div className="h-2 bg-bg-tertiary rounded-full overflow-hidden">
        <div
          className="h-full bg-accent rounded-full transition-all duration-500 ease-out"
          style={{ width: `${percent}%` }}
        />
      </div>
      {preview && (
        <p className="text-xs text-text-tertiary mt-2 truncate">
          当前: {preview}
        </p>
      )}
    </div>
  )
}
