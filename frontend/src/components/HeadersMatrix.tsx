import { ShieldCheck } from 'lucide-react'
import type { HeadersResult } from '../types'
import { Card, Pill, tone } from './Hud'

const st = { pass: 'ok', warn: 'warn', fail: 'bad' } as const

export default function HeadersMatrix({ data }: { data: HeadersResult | null }) {
  return (
    <Card title="HTTP security headers matrix" icon={<ShieldCheck size={14} />} className="lg:col-span-7"
      right={data?.ok ? <span className="font-mono">HTTP {data.status} · {data.latency_ms}ms</span> : undefined}>
      {!data && <Empty text="Run an audit to grade Strict-Transport-Security, CSP, X-Frame-Options, Permissions-Policy and Referrer-Policy." />}
      {data && !data.ok && <Empty text={`Headers unavailable: ${data.error}`} />}
      {data?.ok && (
        <>
          <div className="mb-3 flex items-center gap-3">
            <Pill t={tone(data.grade)}>GRADE {data.grade}</Pill>
            <span className="truncate font-mono text-[11px] text-slate-500">{data.url}</span>
          </div>
          <div className="divide-y divide-white/5">
            {data.checks.map((c) => (
              <div key={c.key} className="grid grid-cols-[1fr_auto] items-start gap-x-4 gap-y-1 py-3">
                <div className="min-w-0">
                  <div className="font-mono text-[13px] text-cyan-100">{c.name}</div>
                  <div className="text-xs text-slate-400">{c.note}. <span className="text-slate-600">{c.why}</span></div>
                  {c.value && <div className="mt-1 truncate font-mono text-[11px] text-slate-600" title={c.value}>{c.value}</div>}
                </div>
                <div className="flex flex-col items-end gap-1.5">
                  <Pill t={st[c.status]}>{c.status === 'pass' ? 'PASS' : c.status === 'warn' ? 'WEAK' : 'MISSING'}</Pill>
                  <span className="font-mono text-[11px] text-slate-500">{c.earned}/{c.weight}</span>
                </div>
              </div>
            ))}
          </div>
          {data.disclosure.map((d) => (
            <div key={d} className="mt-2 rounded-lg border border-amber-500/25 bg-amber-500/5 px-3 py-2 font-mono text-[11.5px] text-amber-300">Info disclosure · {d}</div>
          ))}
        </>
      )}
    </Card>
  )
}

export function Empty({ text }: { text: string }) {
  return <div className="grid min-h-[140px] place-items-center rounded-xl border border-dashed border-white/10 px-6 text-center text-sm text-slate-500">{text}</div>
}
