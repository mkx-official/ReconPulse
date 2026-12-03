import { Globe } from 'lucide-react'
import type { DnsResult } from '../types'
import { Card, Pill } from './Hud'
import { Empty } from './HeadersMatrix'

export default function DnsCard({ data }: { data: DnsResult | null }) {
  return (
    <Card title="DNS records" icon={<Globe size={14} />} className="lg:col-span-4">
      {!data && <Empty text="A, AAAA, MX, TXT, NS and CAA records plus SPF and DMARC status." />}
      {data?.ok && (
        <>
          <div className="mb-3 flex flex-wrap gap-2">
            <Pill t={data.email_auth.spf ? 'ok' : 'bad'}>SPF</Pill>
            <Pill t={data.email_auth.dmarc ? (data.email_auth.dmarc_policy === 'none' ? 'warn' : 'ok') : 'bad'}>
              DMARC{data.email_auth.dmarc_policy ? ` p=${data.email_auth.dmarc_policy}` : ''}
            </Pill>
            <Pill t={data.email_auth.caa ? 'ok' : 'warn'}>CAA</Pill>
          </div>
          <div className="scroll-thin max-h-[262px] space-y-2.5 overflow-auto pr-1">
            {['A', 'AAAA', 'MX', 'NS', 'TXT', 'CAA'].map((t) => (
              <div key={t} className="grid grid-cols-[44px_1fr] gap-2 text-[12.5px]">
                <span className="label pt-0.5">{t}</span>
                <span className="break-all font-mono text-slate-300">
                  {(data.records[t] ?? []).slice(0, 3).map((v, i) => <div key={i} className="truncate" title={v}>{v}</div>)}
                  {!(data.records[t] ?? []).length && <span className="text-slate-600">none</span>}
                </span>
              </div>
            ))}
          </div>
        </>
      )}
    </Card>
  )
}
