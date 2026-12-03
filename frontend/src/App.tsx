import { useState } from 'react'
import { ShieldAlert } from 'lucide-react'
import AssetsTable from './components/AssetsTable'
import CertCard from './components/CertCard'
import DnsCard from './components/DnsCard'
import HeadersMatrix from './components/HeadersMatrix'
import ScoreGauge from './components/ScoreGauge'
import TargetBar from './components/TargetBar'
import Telemetry from './components/Telemetry'
import TopBar from './components/TopBar'
import { useAudit } from './useAudit'

export default function App() {
  const { phase, logs, result, error, target, start } = useAudit()
  const [exporting, setExporting] = useState(false)
  const initial = new URLSearchParams(window.location.search).get('domain') ?? 'example.com'

  const exportReport = async () => {
    if (!result) return
    setExporting(true)
    try {
      let res = await fetch(`/api/report?domain=${encodeURIComponent(result.domain)}`)
      if (res.status === 429) { await new Promise((r) => setTimeout(r, 2300)); res = await fetch(`/api/report?domain=${encodeURIComponent(result.domain)}`) }
      if (!res.ok) throw new Error(String(res.status))
      const url = URL.createObjectURL(await res.blob())
      const a = document.createElement('a')
      a.href = url; a.download = `reconpulse-${result.domain}.html`; a.click()
      URL.revokeObjectURL(url)
    } catch { alert('Export failed. Try again in a moment.') }
    finally { setExporting(false) }
  }

  return (
    <div className="min-h-screen">
      <TopBar phase={phase} canExport={phase === 'done'} exporting={exporting} onExport={exportReport} />
      <main className="mx-auto max-w-[1240px] space-y-5 px-5 pb-16 pt-6">
        <div className="fade-up">
          <div className="label mb-2">Web security posture · attack surface intelligence</div>
          <h1 className="text-3xl font-bold tracking-tight sm:text-[40px] sm:leading-[1.1]">
            {result ? <span className="font-mono">{result.domain}</span> : <>Know your <span className="bg-gradient-to-r from-cyan-300 to-emerald-400 bg-clip-text text-transparent">exposure</span>.</>}
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-400">
            Passive, defensive checks only: one HTTPS request, one TLS handshake, DNS lookups and public Certificate Transparency logs. Audit domains you own or are authorized to assess.
          </p>
        </div>
        <TargetBar running={phase === 'running'} onStart={start} initial={target || initial} />
        {phase === 'error' && (
          <div className="flex items-center gap-3 rounded-xl border border-rose-500/30 bg-rose-500/5 px-4 py-3 text-sm text-rose-300"><ShieldAlert size={18} />{error}</div>
        )}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <ScoreGauge posture={result?.posture ?? null} running={phase === 'running'} />
          <Telemetry logs={logs} running={phase === 'running'} />
          <HeadersMatrix data={result?.headers ?? null} />
          <CertCard data={result?.tls ?? null} />
          <AssetsTable data={result?.dns ?? null} />
          <DnsCard data={result?.dns ?? null} />
        </div>
      </main>
    </div>
  )
}
