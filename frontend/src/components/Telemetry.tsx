import { Terminal } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { LogLine } from '../types'
import { Card } from './Hud'

const color = { info: 'text-slate-400', ok: 'text-emerald-400', warn: 'text-amber-400', error: 'text-rose-400' } as const
const mark = { info: '·', ok: '✓', warn: '!', error: '✗' } as const

export default function Telemetry({ logs, running }: { logs: LogLine[]; running: boolean }) {
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => { box.current?.scrollTo({ top: box.current.scrollHeight, behavior: 'smooth' }) }, [logs])
  return (
    <Card title="Live telemetry stream" icon={<Terminal size={14} />} className="lg:col-span-8"
      right={<span className="font-mono">{running ? 'streaming' : 'idle'}</span>}>
      <div ref={box} className="scroll-thin h-[300px] overflow-y-auto rounded-xl border border-white/5 bg-black/50 p-4 font-mono text-[12.5px] leading-relaxed">
        {logs.length === 0 && <div className="text-slate-600">$ awaiting target. Enter a domain and press Initiate Audit.</div>}
        {logs.map((l, i) => (
          <div key={i} className="flex gap-3">
            <span className="shrink-0 text-slate-600">{l.t}</span>
            <span className={`shrink-0 ${color[l.level]}`}>{mark[l.level]}</span>
            <span className={color[l.level]}>{l.msg}</span>
          </div>
        ))}
        {running && <div className="mt-1 text-cyan-300"><span className="animate-pulse">▌</span></div>}
      </div>
    </Card>
  )
}
