import { useState, type ReactNode } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfmStub from './remarkStub'
import { api, ApiError } from './api'

/** Provenance badge: every panel says where its content came from. */
const TONES: Record<string, string> = {
  live: 'border-live/50 text-live', mock: 'border-mock/50 text-mock', offline: 'border-offline/50 text-offline',
  synthetic: 'border-accent/50 text-accent', error: 'border-bad/50 text-bad', pending: 'border-mock/50 text-mock',
}
export const Badge = ({ kind, children }: { kind: string; children: ReactNode }) => (
  <span className={`inline-flex items-center gap-1.5 rounded border px-1.5 py-0.5 text-xs ${TONES[kind] ?? TONES.offline}`}>
    <span className="h-1.5 w-1.5 rounded-full bg-current" />{children}
  </span>
)
export const modeBadge = (mode?: string) =>
  mode === 'live' ? <Badge kind="live">Written by Claude</Badge>
  : mode === 'mock' ? <Badge kind="mock">Mock data</Badge>
  : <Badge kind="offline">Offline template</Badge>

export const Panel = ({ title, aside, children, className = '' }: { title?: string; aside?: ReactNode; children: ReactNode; className?: string }) => (
  <section className={`rounded-md border border-line bg-panel ${className}`}>
    {(title || aside) && (
      <header className="flex items-center justify-between gap-3 border-b border-line px-4 py-2.5">
        <h2 className="font-semibold">{title}</h2>{aside}
      </header>
    )}
    <div className="p-4">{children}</div>
  </section>
)

export const Btn = ({ children, onClick, disabled, kind = 'primary', title }: { children: ReactNode; onClick?: () => void; disabled?: boolean; kind?: 'primary' | 'ghost' | 'danger'; title?: string }) => (
  <button title={title} disabled={disabled} onClick={onClick}
    className={`rounded px-3 py-1.5 text-sm font-medium transition-colors ${
      kind === 'primary' ? 'bg-accent text-white hover:bg-[#3b7be8]'
      : kind === 'danger' ? 'border border-bad/60 text-bad hover:bg-bad/10'
      : 'border border-line text-ink hover:bg-panel-2'}`}>{children}</button>
)

export const Md = ({ text }: { text: string }) => (
  <div className="md"><ReactMarkdown remarkPlugins={remarkGfmStub}>{text}</ReactMarkdown></div>
)

export const Empty = ({ children }: { children: ReactNode }) => <p className="py-6 text-center text-muted">{children}</p>
export const ErrorNote = ({ error }: { error: string }) => error ? <p role="alert" className="mb-3 rounded border border-bad/50 bg-bad/10 px-3 py-2 text-bad">{error}</p> : null

export const Table = ({ head, rows }: { head: string[]; rows: ReactNode[][] }) => (
  <div className="overflow-x-auto">
    <table className="w-full text-left">
      <thead><tr className="border-b border-line text-muted">{head.map(h => <th key={h} className="px-2 py-1.5 font-medium">{h}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i} className="border-b border-line/50 align-top">{r.map((c, j) => <td key={j} className="px-2 py-1.5">{c}</td>)}</tr>)}</tbody>
    </table>
  </div>
)

/** Runs an async action with loading + error state. */
export function useAction<T>(fn: (...a: any[]) => Promise<T>) {
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [data, setData] = useState<T | null>(null)
  const run = async (...a: any[]) => {
    setBusy(true); setError('')
    try { const r = await fn(...a); setData(r); return r } catch (e) { setError(e instanceof ApiError ? e.message : 'Something went wrong. Check the API is running.') } finally { setBusy(false) }
  }
  return { run, busy, error, data, setData }
}

export const ReportView = ({ r }: { r: { id: number; title: string; mode: string; body_markdown: string; note?: string } }) => {
  const [err, setErr] = useState('')
  const dl = async (f: 'pdf' | 'docx') => { try { await api.download(`/reports/${r.id}/export/${f}`, `${r.title}.${f}`) } catch (e) { setErr((e as Error).message) } }
  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        {modeBadge(r.mode)}<Badge kind="synthetic">Synthetic demo data</Badge>
        <span className="flex-1" />
        <Btn kind="ghost" onClick={() => dl('pdf')}>Export PDF</Btn><Btn kind="ghost" onClick={() => dl('docx')}>Export Word</Btn>
      </div>
      <ErrorNote error={err} />
      {r.note && <p className="mb-2 text-muted">{r.note}</p>}
      <Md text={r.body_markdown} />
    </div>
  )
}
