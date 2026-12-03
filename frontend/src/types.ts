export type Level = 'info' | 'ok' | 'warn' | 'error'
export interface LogLine { t: string; level: Level; msg: string }

export interface HeaderCheck {
  key: string; name: string; present: boolean; status: 'pass' | 'warn' | 'fail'
  value: string; note: string; why: string; weight: number; earned: number
}
export interface HeadersResult {
  ok: boolean; error?: string; score: number; grade: string; url?: string; status?: number
  latency_ms?: number; https?: boolean; checks: HeaderCheck[]; disclosure: string[]
}
export interface TlsResult {
  ok: boolean; error?: string; subject?: string; issuer?: string; not_before?: string; not_after?: string
  days_remaining?: number; lifetime_days?: number; elapsed_pct?: number; san_count?: number; sans?: string[]
  key?: string; signature?: string; fingerprint_sha256?: string; protocol?: string; cipher?: string
  cipher_bits?: number; findings?: string[]
}
export interface Asset { name: string; ips: string[]; live: boolean }
export interface DnsResult {
  ok: boolean; error?: string; records: Record<string, string[]>
  email_auth: { spf: boolean; dmarc: boolean; dmarc_policy: string; caa: boolean }
  ct_source: string; ct_error: string; assets: Asset[]; asset_total: number
}
export interface Posture {
  score: number; grade: string
  breakdown: { headers: number; tls: number; dns: number }
  weights: { headers: number; tls: number; dns: number }
}
export interface AuditResult {
  domain: string; generated_at: string; elapsed_s: number; posture: Posture
  headers: HeadersResult; tls: TlsResult; dns: DnsResult
}
