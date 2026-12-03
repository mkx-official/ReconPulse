import { Crosshair, Zap } from 'lucide-react'
import { useState } from 'react'

export default function TargetBar({ running, onStart, initial }: { running: boolean; onStart: (d: string) => void; initial: string }) {
  const [value, setValue] = useState(initial)
  const submit = (e: React.FormEvent) => { e.preventDefault(); if (value.trim() && !running) onStart(value.trim()) }
  return (
    <form onSubmit={submit} className="hud fade-up p-3 sm:p-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <label className="flex flex-1 items-center gap-3 rounded-xl border border-cyan-500/15 bg-black/40 px-4 py-3 focus-within:border-cyan-400/60 focus-within:shadow-[0_0_24px_-6px_#00F0FF88]">
          <Crosshair size={18} className="text-cyan-300" />
          <span className="label hidden sm:block">Target</span>
          <input value={value} onChange={(e) => setValue(e.target.value)} spellCheck={false} autoComplete="off"
            placeholder="example.com" aria-label="Target domain"
            className="w-full bg-transparent font-mono text-[15px] text-white outline-none placeholder:text-slate-600" />
        </label>
        <button type="submit" disabled={running}
          className="group relative inline-flex items-center justify-center gap-2 overflow-hidden rounded-xl px-7 py-3.5 text-sm font-bold uppercase tracking-[0.18em] text-[#031014] transition disabled:opacity-60"
          style={{ background: 'linear-gradient(120deg,#00F0FF,#10B981)', boxShadow: '0 0 34px -6px #00F0FF99' }}>
          <Zap size={16} className={running ? 'animate-pulse' : ''} />
          {running ? 'Scanning...' : 'Initiate Audit'}
          <span className="pointer-events-none absolute inset-0 -translate-x-full bg-gradient-to-r from-transparent via-white/40 to-transparent group-hover:animate-[scan_0.9s_ease]" />
        </button>
      </div>
    </form>
  )
}
