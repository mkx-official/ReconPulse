import type { ReactNode } from 'react'

export const tone = (grade: string) =>
  ['A+', 'A', 'B'].includes(grade) ? 'ok' : ['C', 'D'].includes(grade) ? 'warn' : grade === 'F' ? 'bad' : 'na'

export const toneColor = { ok: '#10B981', warn: '#F59E0B', bad: '#F43F5E', na: '#566175' } as const
export type Tone = keyof typeof toneColor

export function Card({ title, icon, right, className = '', children }: {
  title: string; icon?: ReactNode; right?: ReactNode; className?: string; children: ReactNode
}) {
  return (
    <section className={`hud fade-up p-5 ${className}`}>
      <div className="mb-4 flex items-center gap-2">
        {icon && <span className="text-cyan-300">{icon}</span>}
        <h2 className="label">{title}</h2>
        {right && <div className="ml-auto text-xs text-slate-400">{right}</div>}
      </div>
      {children}
    </section>
  )
}

export function Pill({ t, children }: { t: Tone; children: ReactNode }) {
  const c = toneColor[t]
  return (
    <span className="pill" style={{ color: c, borderColor: `${c}55`, background: `${c}1f` }}>
      {children}
    </span>
  )
}
