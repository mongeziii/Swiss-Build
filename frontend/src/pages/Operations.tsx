import { useEffect, useState } from 'react'
import { api, type Json } from '../api'
import { Badge, Btn, Empty, ErrorNote, Md, Panel, ReportView, Table, modeBadge, useAction } from '../ui'

function useList(path: string) {
  const [data, setData] = useState<any>(null); const [error, setError] = useState('')
  const load = () => api.get(path).then(setData).catch(e => setError(e.message))
  useEffect(() => { load() }, [path])
  return { data, error, load }
}

export function Automation(_: { me: Json }) {
  const { data, error, load } = useList('/automations'); const [cron, setCron] = useState<Record<string, string>>({})
  const run = useAction((k: string) => api.post(`/automations/${k}/run`).then(r => { load(); return r }))
  const save = useAction((k: string) => api.patch('/automations/' + k, { schedule_cron: cron[k] }).then(r => { load(); return r }))
  return (
    <div className="space-y-5">
      <ErrorNote error={error || run.error || save.error} />
      <Panel title="Scheduled automations" aside={<span className="text-muted">Cron: minute hour day month weekday (Africa/Johannesburg)</span>}>
        <Table head={['Automation', 'Schedule', 'Last run', '']} rows={data?.jobs.map((j: Json) => [j.name,
          <span key="c" className="flex gap-1"><input className="w-32 rounded border border-line bg-navy-950 px-2 py-1 font-mono text-xs" aria-label={`Schedule for ${j.name}`} value={cron[j.key] ?? j.schedule_cron} onChange={e => setCron({ ...cron, [j.key]: e.target.value })} />
            {cron[j.key] && cron[j.key] !== j.schedule_cron && <Btn kind="ghost" onClick={() => save.run(j.key)}>Save</Btn>}</span>,
          <span key="l">{j.last_run_at ?? 'Never'} <Badge kind={j.last_status === 'success' ? 'live' : j.last_status === 'failed' ? 'error' : 'offline'}>{j.last_status}</Badge></span>,
          <Btn key="r" kind="ghost" disabled={run.busy} onClick={() => run.run(j.key)}>Run now</Btn>]) ?? []} />
        {save.data && <p className="mt-2 text-muted">{save.data.note}</p>}
      </Panel>
      <Panel title="Execution history">
        {data?.history.length ? <Table head={['Started', 'Automation', 'Result', 'Attempts', 'Mode', 'Message']} rows={data.history.map((h: Json) => [h.started.replace('T', ' '), h.job,
          <Badge key="s" kind={h.status === 'success' ? 'live' : 'error'}>{h.status}</Badge>, h.attempts, modeBadge(h.mode), h.message])} /> : <Empty>No runs yet. Use Run now.</Empty>}
      </Panel>
    </div>
  )
}

export function Documents(_: { me: Json }) {
  const { data, error } = useList('/documents'); const [sel, setSel] = useState<Json | null>(null); const [rep, setRep] = useState<Json | null>(null)
  const open = useAction((id: number) => api.get('/documents/' + id).then(d => { setSel(d); setRep(null) }))
  const analyse = useAction((id: number) => api.post(`/documents/${id}/analyse`).then(setRep))
  return (
    <div className="grid gap-5 lg:grid-cols-[22rem_1fr]">
      <Panel title="Documents"><ErrorNote error={error || open.error} />
        <ul className="space-y-2">{data?.map((d: Json) => <li key={d.id}><button className="w-full rounded border border-line p-2 text-left hover:bg-panel-2" onClick={() => open.run(d.id)}>
          <div>{d.title}</div><div className="mt-1 flex gap-2 text-xs text-muted"><span>{d.department}</span><Badge kind={d.classification === 'confidential' ? 'pending' : 'offline'}>{d.classification}</Badge></div></button></li>)}</ul>
        {data && !data.length && <Empty>No documents available for your role.</Empty>}
      </Panel>
      <Panel title={sel?.title ?? 'Select a document'}>
        {sel ? <><p className="mb-3 whitespace-pre-wrap">{sel.content}</p><Btn disabled={analyse.busy} onClick={() => analyse.run(sel.id)}>{analyse.busy ? 'Analysing…' : 'Analyse document'}</Btn>
          <ErrorNote error={analyse.error} />{rep && <div className="mt-4 border-t border-line pt-4"><div className="mb-2">{modeBadge(rep.mode)}</div><Md text={rep.body_markdown} /></div>}</> : <Empty>Choose a document to read or analyse.</Empty>}
      </Panel>
    </div>
  )
}

export function Reports(_: { me: Json }) {
  const { data, error } = useList('/reports'); const [sel, setSel] = useState<Json | null>(null)
  const open = useAction((id: number) => api.get('/reports/' + id).then(setSel))
  return (
    <div className="grid gap-5 lg:grid-cols-[22rem_1fr]">
      <Panel title="Generated reports"><ErrorNote error={error || open.error} />
        {data?.length ? <ul className="space-y-2">{data.map((r: Json) => <li key={r.id}><button className="w-full rounded border border-line p-2 text-left hover:bg-panel-2" onClick={() => open.run(r.id)}>
          <div>{r.title}</div><div className="mt-1 flex items-center gap-2 text-xs text-muted">{r.created_at.replace('T', ' ')} {modeBadge(r.mode)}</div></button></li>)}</ul> : <Empty>No reports yet. Create one from the dashboard quick actions.</Empty>}
      </Panel>
      <Panel title={sel?.title ?? 'Select a report'}>{sel ? <ReportView r={sel as any} /> : <Empty>Choose a report to read or export.</Empty>}</Panel>
    </div>
  )
}

export function Audit(_: { me: Json }) {
  const { data, error } = useList('/audit?limit=200')
  return (
    <Panel title="Audit log" aside={<span className="text-muted">Most recent 200 events</span>}>
      <ErrorNote error={error} />
      <Table head={['Time (UTC)', 'Actor', 'Action', 'Resource', 'Outcome', 'Detail']} rows={data?.map((a: Json) => [a.at.replace('T', ' '), a.actor, a.action, a.resource,
        <Badge key="o" kind={a.outcome === 'ok' ? 'live' : 'error'}>{a.outcome}</Badge>, <span key="d" className="text-muted">{a.detail}</span>]) ?? []} />
    </Panel>
  )
}

export function Settings(_: { me: Json }) {
  const { data, error } = useList('/settings'); const purge = useAction(() => api.post('/settings/retention/purge'))
  return (
    <div className="max-w-2xl space-y-5">
      <ErrorNote error={error || purge.error} />
      {data && <Panel title="Environment and governance">
        <dl className="space-y-2">
          <div><dt className="text-muted">Environment</dt><dd>{data.environment}</dd></div>
          <div><dt className="text-muted">Claude</dt><dd>{data.ai.live_enabled ? <Badge kind="live">Live: {data.ai.model}</Badge> : <Badge kind="offline">Offline: needs API key and governance approval</Badge>}</dd></div>
          <div><dt className="text-muted">Microsoft 365</dt><dd>{data.m365_configured ? <Badge kind="live">Configured</Badge> : <Badge kind="mock">Awaiting credentials</Badge>}</dd></div>
          <div><dt className="text-muted">Secrets</dt><dd>{data.secrets}</dd></div>
        </dl></Panel>}
      {data && <Panel title="Data retention"><p className="mb-3">Audit logs and reports older than {data.data_retention_days} days can be purged. The purge itself is audited.</p>
        <Btn kind="danger" disabled={purge.busy} onClick={() => purge.run()}>Purge expired records</Btn>
        {purge.data && <p className="mt-2 text-muted">Deleted {purge.data.deleted_audit_logs} audit entries and {purge.data.deleted_reports} reports.</p>}</Panel>}
    </div>
  )
}
