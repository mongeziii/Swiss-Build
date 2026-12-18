import { useEffect, useRef, useState } from 'react'
import { api, type Json } from '../api'
import { Badge, Btn, ErrorNote, Md, Panel, modeBadge, useAction } from '../ui'

const ROLES: [string, string][] = [['executive_assistant', 'Executive assistant'], ['business_analyst', 'Business analyst'], ['reporting_specialist', 'Reporting specialist'], ['supplier_analyst', 'Supplier analyst'], ['document_assistant', 'Document assistant']]
type Msg = { who: 'me' | 'ai'; text: string; mode?: string; note?: string }

export default function Assistant(_: { me: Json }) {
  const [role, setRole] = useState('executive_assistant'); const [text, setText] = useState(''); const [msgs, setMsgs] = useState<Msg[]>([]); const [st, setSt] = useState<Json | null>(null)
  const end = useRef<HTMLDivElement>(null)
  const send = useAction(async () => {
    const m = text.trim(); if (!m) return; setText(''); setMsgs(x => [...x, { who: 'me', text: m }])
    const r = await api.post('/ai/chat', { role, message: m, session_id: 'main' }); setMsgs(x => [...x, { who: 'ai', text: r.reply, mode: r.mode, note: r.note }]); api.get('/ai/status').then(setSt)
  })
  useEffect(() => { api.get('/ai/status').then(setSt).catch(() => {}) }, [])
  useEffect(() => { end.current?.scrollIntoView({ block: 'end' }) }, [msgs])
  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_18rem]">
      <Panel title="Conversation">
        <div className="mb-3 flex flex-wrap gap-2" role="radiogroup" aria-label="AI role">
          {ROLES.map(([k, l]) => <button key={k} role="radio" aria-checked={role === k} onClick={() => setRole(k)} className={`rounded border px-2.5 py-1 ${role === k ? 'border-accent bg-accent/15' : 'border-line text-muted'}`}>{l}</button>)}
        </div>
        <div className="h-[26rem] space-y-3 overflow-y-auto rounded border border-line bg-navy-950 p-3" aria-live="polite">
          {!msgs.length && <p className="text-muted">Ask about sales, suppliers, stock or documents. The selected role sets Claude's instructions.</p>}
          {msgs.map((m, i) => <div key={i} className={m.who === 'me' ? 'ml-auto max-w-[80%] rounded bg-accent/20 px-3 py-2' : 'max-w-[90%] rounded bg-panel-2 px-3 py-2'}>
            {m.who === 'ai' && <div className="mb-1">{modeBadge(m.mode)}</div>}<Md text={m.text} />{m.note && <p className="mt-1 text-xs text-muted">{m.note}</p>}</div>)}
          <div ref={end} />
        </div>
        <ErrorNote error={send.error} />
        <form className="mt-3 flex gap-2" onSubmit={e => { e.preventDefault(); send.run() }}>
          <input className="flex-1 rounded border border-line bg-navy-950 px-3 py-2" value={text} maxLength={4000} onChange={e => setText(e.target.value)} placeholder="Ask a question" aria-label="Message" />
          <Btn disabled={send.busy || !text.trim()}>{send.busy ? 'Sending…' : 'Send'}</Btn>
        </form>
      </Panel>
      <Panel title="Claude status">
        {st && <dl className="space-y-2">
          <div><dt className="text-muted">API key</dt><dd>{st.api_key_present ? 'Present' : 'Not configured'}</dd></div>
          <div><dt className="text-muted">Data governance approval</dt><dd>{st.external_processing_approved ? 'Approved' : 'Not approved'}</dd></div>
          <div><dt className="text-muted">Mode</dt><dd>{st.live_enabled ? <Badge kind="live">Live</Badge> : <Badge kind="offline">Offline</Badge>}</dd></div>
          <div><dt className="text-muted">Tokens used</dt><dd>{st.usage.input_tokens} in / {st.usage.output_tokens} out ({st.usage.calls} calls)</dd></div>
        </dl>}
        <p className="mt-3 text-xs text-muted">Business data is only sent to Claude when both a key is set and external processing is approved in the environment.</p>
      </Panel>
    </div>
  )
}
