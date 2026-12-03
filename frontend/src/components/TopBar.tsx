import { Activity, Download, Radar } from 'lucide-react'
import type { Phase } from '../useAudit'

const status = {
  idle: ['ENGINE READY', '#10B981'],
  running: ['AUDIT RUNNING', '#00F0FF'],
  done: ['AUDIT COMPLETE', '#10B981'],
  error: ['ENGINE ALERT', '#F43F5E'],
} as const

export default function TopBar({ phase, canExport, exporting, onExport }: {
  phase: Phase; canExport: boolean; exporting: boolean; onExport: () => void
}) {
  const [label, color] = status[phase]
  return (
    <header className="sticky top-0 z-30 border-b border-cyan-500/10 bg-[#05070A]/70 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1240px] items-center gap-4 px-5 py-3">
        <div className="flex items-center gap-2.5">
          <span className="grid h-8 w-8 place-items-center rounded-lg border border-cyan-400/40 bg-cyan-400/10 text-cyan-300"
                style={{ boxShadow: '0 0 20px -4px #00F0FF88' }}>
            <Radar size={17} />
          </span>
          <span className="text-[15px] font-bold uppercase tracking-[0.16em]">Recon<span className="text-cyan-300">Pulse</span></span>
        </div>
        <span className="pill ml-2 hidden sm:inline-flex" style={{ color, borderColor: `${color}55`, background: `${color}14` }}>
          <span className={`h-1.5 w-1.5 rounded-full ${phase === 'running' ? 'animate-pulse' : ''}`}
                style={{ background: color, boxShadow: `0 0 8px ${color}` }} />
          {label}
        </span>
        <div className="ml-auto flex items-center gap-3">
          <span className="hidden items-center gap-1.5 font-mono text-[11px] text-slate-500 md:flex"><Activity size={13} /> passive mode</span>
          <button onClick={onExport} disabled={!canExport || exporting}
            className="inline-flex items-center gap-2 rounded-lg border border-cyan-400/30 bg-cyan-400/5 px-3.5 py-1.5 text-xs font-semibold text-cyan-200 transition enabled:hover:bg-cyan-400/15 disabled:cursor-not-allowed disabled:opacity-40">
            <Download size={14} /> {exporting ? 'Exporting...' : 'Export Report'}
          </button>
        </div>
      </div>
    </header>
  )
}
