import { useEffect, useState } from 'react'
import { api, type Json } from '../api'
import { Badge, Btn, ErrorNote, Panel, Table, useAction } from '../ui'

export function M365({ me }: { me: Json }) {
  const [st, setSt] = useState<Json | null>(null); const [mail, setMail] = useState<Json | null>(null); const [cal, setCal] = useState<Json | null>(null); const [files, setFiles] = useState<Json | null>(null)
  const [appr, setAppr] = useState<Json[]>([]); const [err, setErr] = useState('')
  const canApprove = me.permissions.includes('approvals')
  const refresh = () => { if (canApprove) api.get('/approvals').then(setAppr).catch(e => setErr(e.message)) }
  useEffect(() => { Promise.all([api.get('/m365/status'), api.get('/m365/emails'), api.get('/m365/calendar'), api.get('/m365/files')]).then(([a, b, c, d]) => { setSt(a); setMail(b); setCal(c); setFiles(d) }).catch(e => setErr(e.message)); refresh() }, [])
  const draft = useAction((m: Json) => api.post('/approvals', { action_type: 'send_email', summary: `Reply to ${m.from}: Re: ${m.subject}`,
    payload: { to: m.from, subject: 'Re: ' + m.subject, body: 'Thank you for the notice. Please confirm the revised delivery date and quantity in writing.' } }).then(r => { refresh(); return r }))
  const decide = useAction((id: number, approve: boolean) => api.post(`/approvals/${id}/decision`, { approve }).then(r => { refresh(); return r }))
  return (
    <div className="space-y-5">
      <ErrorNote error={err || draft.error || decide.error} />
      {st && <Panel title="Connection" aside={<Badge kind={st.mode === 'live' ? 'live' : 'mock'}>{st.mode === 'live' ? 'Connected to Microsoft Graph' : 'Awaiting credentials: mock data'}</Badge>}>
        <p className="text-muted">{st.mode === 'live' ? 'Reading from your Microsoft 365 tenant.' : st.enable}</p>
        <p className="mt-1">Services: {st.services.join(', ')}</p></Panel>}
      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Outlook: important mail" aside={mail && <Badge kind={st?.mode === 'live' ? 'live' : 'mock'}>{mail.label}</Badge>}>
          <ul className="space-y-3">{mail?.emails.map((m: Json) => <li key={m.id}><div className="flex justify-between gap-2"><strong>{m.subject}</strong>{m.important && <Badge kind="pending">Important</Badge>}</div>
            <div className="text-muted">{m.from}</div><p>{m.preview}</p>
            {me.permissions.includes('m365') && <div className="mt-1"><Btn kind="ghost" disabled={draft.busy} onClick={() => draft.run(m)}>Request approval to reply</Btn></div>}</li>)}</ul>
        </Panel>
        <Panel title="Calendar" aside={cal && <Badge kind={st?.mode === 'live' ? 'live' : 'mock'}>{cal.label}</Badge>}>
          <ul className="space-y-2">{cal?.events.map((e: Json) => <li key={e.id} className="flex justify-between gap-2"><span>{e.subject}</span><span className="text-muted">{String(e.start).slice(0, 16).replace('T', ' ')}</span></li>)}</ul>
        </Panel>
        <Panel title="OneDrive and SharePoint" aside={files && <Badge kind={st?.mode === 'live' ? 'live' : 'mock'}>{files.label}</Badge>}>
          <ul>{files?.onedrive.map((f: Json) => <li key={f.name}>{f.name}</li>)}{files?.sharepoint.map((f: Json) => <li key={f.name} className="text-muted">SharePoint ({f.site}): {f.name}</li>)}</ul>
        </Panel>
        {canApprove && <Panel title="Approval queue" aside={<span className="text-muted">Nothing is sent until approved</span>}>
          <Table head={['Request', 'Status', '']} rows={appr.map(a => [<span key="s">{a.summary}<div className="text-xs text-muted">by {a.requested_by}</div></span>, <Badge key="b" kind={a.status === 'pending' ? 'pending' : a.status === 'rejected' ? 'error' : 'live'}>{a.status}</Badge>,
            a.status === 'pending' ? <span key="x" className="flex gap-1"><Btn onClick={() => decide.run(a.id, true)}>Approve</Btn><Btn kind="danger" onClick={() => decide.run(a.id, false)}>Reject</Btn></span> : ''])} />
        </Panel>}
      </div>
    </div>
  )
}
