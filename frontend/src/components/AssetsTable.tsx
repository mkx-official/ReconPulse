import { Network } from 'lucide-react'
import type { DnsResult } from '../types'
import { Card, Pill } from './Hud'
import { Empty } from './HeadersMatrix'

export default function AssetsTable({ data }: { data: DnsResult | null }) {
  return (
    <Card title="Certificate transparency assets" icon={<Network size={14} />} className="lg:col-span-8"
      right={data?.ok ? <span className="font-mono">{data.asset_total} found · {data.ct_source}</span> : undefined}>
      {!data && <Empty text="Public subdomains from Certificate Transparency logs (crt.sh) appear here." />}
      {data && data.assets.length === 0 && <Empty text={`No public subdomains found${data.ct_error ? ` (${data.ct_error})` : ''}.`} />}
      {data && data.assets.length > 0 && (
        <div className="scroll-thin max-h-[330px] overflow-auto rounded-xl border border-white/5">
          <table className="w-full text-left text-[13px]">
            <thead className="sticky top-0 bg-[#0A0F1A]">
              <tr className="label"><th className="px-4 py-2.5 font-semibold">Subdomain</th><th className="px-4 py-2.5 font-semibold">Status</th><th className="px-4 py-2.5 font-semibold">IPv4</th></tr>
            </thead>
            <tbody>
              {data.assets.map((a) => (
                <tr key={a.name} className="border-t border-white/5 hover:bg-cyan-400/[0.03]">
                  <td className="px-4 py-2.5 font-mono text-cyan-100">{a.name}</td>
                  <td className="px-4 py-2.5"><Pill t={a.live ? 'ok' : 'na'}>{a.live ? 'LIVE' : 'NO A RECORD'}</Pill></td>
                  <td className="px-4 py-2.5 font-mono text-slate-400">{a.ips.join(', ') || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  )
}
