import { useCallback, useEffect, useRef, useState } from 'react'
import type { AuditResult, LogLine } from './types'

export type Phase = 'idle' | 'running' | 'done' | 'error'

export function useAudit() {
  const [phase, setPhase] = useState<Phase>('idle')
  const [logs, setLogs] = useState<LogLine[]>([])
  const [result, setResult] = useState<AuditResult | null>(null)
  const [error, setError] = useState('')
  const [target, setTarget] = useState('')
  const esRef = useRef<EventSource | null>(null)

  const stop = () => { esRef.current?.close(); esRef.current = null }
  useEffect(() => stop, [])

  const start = useCallback((domain: string) => {
    stop()
    setPhase('running'); setResult(null); setError(''); setTarget(domain)
    setLogs([{ t: new Date().toISOString().slice(11, 19), level: 'info', msg: `initiating audit for ${domain}` }])
    const es = new EventSource(`/api/audit/stream?domain=${encodeURIComponent(domain)}`)
    esRef.current = es
    es.onmessage = (m) => {
      const ev = JSON.parse(m.data)
      if (ev.type === 'log') setLogs((l) => [...l, { t: ev.t, level: ev.level, msg: ev.msg }])
      else if (ev.type === 'result') { setResult(ev.data); setPhase('done'); stop() }
      else if (ev.type === 'error') {
        setError(ev.msg); setPhase('error'); stop()
        setLogs((l) => [...l, { t: new Date().toISOString().slice(11, 19), level: 'error', msg: ev.msg }])
      }
    }
    es.onerror = () => {
      if (esRef.current) { setError('Connection to the audit engine was lost or rate-limited. Wait a moment and retry.'); setPhase('error'); stop() }
    }
  }, [])

  return { phase, logs, result, error, target, start }
}
