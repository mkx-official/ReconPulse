import { LockKeyhole } from 'lucide-react'
import type { TlsResult } from '../types'
import { Card } from './Hud'
import { Empty } from './HeadersMatrix'

export default function CertCard({ data }: { data: TlsResult | null }) {
  const days = data?.days_remaining ?? 0
  const col = days < 0 ? '#F43F5E' : days < 30 ? '#F59E0B' : '#10B981'
  const rows: [string, string | undefined][] = data?.ok ? [
    ['Subject', data.subject], ['Issuer', data.issuer], ['Protocol', data.protocol],
    ['Cipher', data.cipher], ['Key', `${data.key} / ${data.signature}`], ['SANs', String(data.san_count)],
  ] : []
  return (
    <Card title="X.509 SSL/TLS certificate" icon={<LockKeyhole size={14} />} className="lg:col-span-5">
      {!data && <Empty text="Certificate expiry, issuer, TLS protocol and cipher suite appear here." />}
      {data && !data.ok && <Empty text={data.error ?? 'TLS check failed'} />}
      {data?.ok && (
        <>
          <div className="flex items-baseline gap-2">
            <span className="font-mono text-[40px] font-semibold leading-none" style={{ color: col }}>{days}</span>
            <span className="text-sm text-slate-400">days until expiry</span>
          </div>
          <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-white/5">
            <div className="h-full rounded-full" style={{ width: `${data.elapsed_pct}%`, background: `linear-gradient(90deg,#00F0FF,${col})`, boxShadow: `0 0 14px ${col}88` }} />
          </div>
          <div className="mt-1.5 flex justify-between font-mono text-[11px] text-slate-500"><span>{data.not_before}</span><span>{data.elapsed_pct}% of lifetime used</span><span>{data.not_after}</span></div>
          <dl className="mt-5 grid grid-cols-[84px_1fr] gap-x-3 gap-y-2.5 text-[13px]">
            {rows.map(([k, v]) => (
              <div key={k} className="contents">
                <dt className="label pt-0.5">{k}</dt><dd className="break-all font-mono text-slate-200">{v}</dd>
              </div>
            ))}
          </dl>
          {data.findings?.map((f) => <div key={f} className="mt-3 rounded-lg border border-amber-500/25 bg-amber-500/5 px-3 py-2 text-xs text-amber-300">{f}</div>)}
        </>
      )}
    </Card>
  )
}
