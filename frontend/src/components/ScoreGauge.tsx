import { Gauge } from 'lucide-react'
import type { Posture } from '../types'
import { Card, tone, toneColor } from './Hud'

export default function ScoreGauge({ posture, running }: { posture: Posture | null; running: boolean }) {
  const r = 78, circ = 2 * Math.PI * r
  const score = posture?.score ?? 0
  const t = posture ? tone(posture.grade) : 'na'
  const color = posture ? toneColor[t] : '#00F0FF'
  const dash = (circ * score) / 100
  const rows: [string, number | undefined, number][] = [
    ['Headers', posture?.breakdown.headers, 55], ['TLS', posture?.breakdown.tls, 30], ['DNS / Email', posture?.breakdown.dns, 15],
  ]
  return (
    <Card title="Security posture score" icon={<Gauge size={14} />} className="lg:col-span-4">
      <div className="relative mx-auto grid h-[200px] w-[200px] place-items-center">
        <svg viewBox="0 0 200 200" className="h-full w-full -rotate-90">
          <circle cx="100" cy="100" r={r} fill="none" stroke="rgba(255,255,255,.07)" strokeWidth="12" />
          {Array.from({ length: 40 }).map((_, i) => (
            <line key={i} x1="100" y1="8" x2="100" y2="14" stroke="rgba(0,240,255,.25)" strokeWidth="1.5" transform={`rotate(${i * 9} 100 100)`} />
          ))}
          <circle cx="100" cy="100" r={r} fill="none" stroke={color} strokeWidth="12" strokeLinecap="round"
            strokeDasharray={`${dash} ${circ}`} className={running ? 'animate-pulse' : ''}
            style={{ transition: 'stroke-dasharray 1s ease, stroke .4s', filter: `drop-shadow(0 0 9px ${color})` }} />
        </svg>
        <div className="absolute text-center">
          <div className="font-mono text-[54px] font-semibold leading-none" style={{ color: posture ? color : '#334155' }}>
            {posture ? score : '--'}
          </div>
          <div className="mt-1.5 font-mono text-[11px] tracking-[0.22em] text-slate-400">
            {posture ? `GRADE ${posture.grade}` : running ? 'ANALYZING' : 'AWAITING TARGET'}
          </div>
        </div>
      </div>
      <div className="mt-5 space-y-2.5">
        {rows.map(([name, v, w]) => (
          <div key={name}>
            <div className="mb-1 flex justify-between font-mono text-[11px] text-slate-400">
              <span>{name} <span className="text-slate-600">· {w}%</span></span><span>{v ?? '--'}</span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-white/5">
              <div className="h-full rounded-full" style={{ width: `${v ?? 0}%`, background: 'linear-gradient(90deg,#00F0FF,#10B981)', transition: 'width 1s ease' }} />
            </div>
          </div>
        ))}
      </div>
    </Card>
  )
}
