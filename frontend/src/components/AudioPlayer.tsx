import { useRef, useState } from 'react'
import * as api from '../lib/api'

interface AudioPlayerProps {
  taskId: string
}

export function AudioPlayer({ taskId }: AudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement>(null)
  const [isPlaying, setIsPlaying] = useState(false)

  const audioUrl = api.getTaskAudioUrl(taskId)

  const togglePlay = () => {
    if (!audioRef.current) return
    if (isPlaying) {
      audioRef.current.pause()
    } else {
      audioRef.current.play()
    }
  }

  return (
    <div className="p-4 rounded-lg border border-border bg-bg-secondary">
      <audio
        ref={audioRef}
        src={audioUrl}
        onPlay={() => setIsPlaying(true)}
        onPause={() => setIsPlaying(false)}
        onEnded={() => setIsPlaying(false)}
        controls
        className="w-full mb-3"
      />
      <div className="flex gap-2">
        <button
          onClick={togglePlay}
          className="flex-1 py-2 rounded-md border border-border text-sm text-text-secondary hover:bg-bg-tertiary transition-colors"
        >
          {isPlaying ? '⏸ 暂停' : '▶ 播放'}
        </button>
        <a
          href={audioUrl}
          download
          className="flex-1 py-2 rounded-md bg-accent text-white text-sm text-center hover:bg-accent-hover transition-colors"
        >
          ↓ 下载 WAV
        </a>
      </div>
    </div>
  )
}
