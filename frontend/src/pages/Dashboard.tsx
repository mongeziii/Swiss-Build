import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, zar, type Json } from '../api'
import { Badge, Btn, Empty, ErrorNote, Panel, ReportView, modeBadge, useAction } from '../ui'

const ACTIONS: [string, string][] = [
  ['executive_briefing', 'Executive briefing'], ['management_report', 'Management report'], ['supplier_analysis', 'Supplier performance'],
  ['sales_analysis', 'Sales performance'], ['operational_review', 'Operational review'], ['meeting_brief', 'Meeting brief'], ['summarise_documents', 'Summarise documents'],
]

const Kpi = ({ label, value, sub }: { label: string; value: string; sub?: string }) => (
  <div className="rounded-md border border-line bg-panel p-4"><div className="text-muted">{label}</div><div className="mt-1 text-2xl font-semibold">{value}</div>{sub && <div className="text-xs text-muted">{sub}</div>}</div>
)

export default function Dashboard({ me }: { me: Json }) {
  const [d, setD] = useState<Json | null>(null); const [err, setErr] = useState('')
  const act = useAction((name: string) => api.post('/actions/' + name))
  const letter = useAction(() => api.post('/actions/business_letter/draft', { audience: 'Supplier', purpose: 'Follow-up on delayed steel delivery', details: 'Please confirm a revised delivery date and quantity for the open purchase order.' }))
  const load = () => api.get('/dashboard').then(setD).catch(e => setErr(e.message))
  useEffect(() => { load() }, [])
  const result = (letter.data ?? act.data) as Json | null
  const canAct = me.permissions.includes('reports')
  if (!d) return <ErrorNote error={err || ''} />
  const o = d.operations; const s = o?.sales
  return (
    <div className="space-y-5">
      <ErrorNote error={err} />
      <div className="flex flex-wrap gap-2">
        <Badge kind={d.ai.live_enabled ? 'live' : 'offline'}>{d.ai.live_enabled ? `Claude live (${d.ai.model})` : 'Claude not enabled: reports use offline templates'}</Badge>
        {d.calendar && <Badge kind={d.calendar.mode === 'live' ? 'live' : 'mock'}>{d.calendar.source}</Badge>}
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {s && <Kpi label="Revenue, last 30 days" value={zar(s.current.revenue_zar)} sub={`${s.revenue_change_pct > 0 ? '+' : ''}${s.revenue_change_pct}% vs previous 30 days`} />}
        {o && <Kpi label="Low-stock products" value={String(o.inventory_low_stock_count)} sub={`${o.open_purchase_orders} purchase orders open or partial`} />}
        <Kpi label="Automation success" value={d.automation.success_rate_pct == null ? 'No runs yet' : d.automation.success_rate_pct + '%'} sub={`${d.automation.success} succeeded, ${d.automation.failed} failed`} />
        <Kpi label="Estimated time saved" value={`${d.automation.minutes_saved} min`} sub="Estimate: fixed minutes per run" />
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi label="Reports generated" value={String(d.reports_generated)} />
        <Kpi label="Documents summarised" value={String(d.documents_processed)} />
        <Kpi label="Tasks completed" value={String(d.tasks.completed)} />
        <Kpi label="Approvals pending" value={String(d.tasks.pending)} />
      </div>
      {canAct && (
        <Panel title="Quick actions" aside={<span className="text-muted">Each action runs on the server and is logged</span>}>
          <div className="flex flex-wrap gap-2">
            {ACTIONS.map(([k, l]) => <Btn key={k} kind="ghost" disabled={act.busy} onClick={() => { letter.setData(null); act.run(k).then(load) }}>{l}</Btn>)}
            <Btn kind="ghost" disabled={letter.busy} onClick={() => { act.setData(null); letter.run().then(load) }}>Draft supplier letter</Btn>
          </div>
          <ErrorNote error={act.error || letter.error} />
          {(act.busy || letter.busy) && <p className="mt-3 text-muted">Working…</p>}
        </Panel>)}
      {result && <Panel title={result.title} aside={modeBadge(result.mode)}><ReportView r={result as any} /></Panel>}
      <div className="grid gap-5 lg:grid-cols-2">
        {s && (
          <Panel title="Revenue by region, last 30 days">
            <div className="h-60" role="img" aria-label="Bar chart of revenue by region">
              <ResponsiveContainer><BarChart data={s.by_region}>
                <CartesianGrid stroke="#263246" vertical={false} /><XAxis dataKey="region" stroke="#8a97ab" fontSize={12} /><YAxis stroke="#8a97ab" fontSize={12} tickFormatter={(v: number) => `R${Math.round(v / 1000)}k`} />
                <Tooltip contentStyle={{ background: '#151c27', border: '1px solid #263246' }} formatter={(v) => zar(Number(v))} /><Bar dataKey="revenue_zar" fill="#4c8df6" radius={[3, 3, 0, 0]} />
              </BarChart></ResponsiveContainer>
            </div>
          </Panel>)}
        {d.calendar && (
          <Panel title="Upcoming events" aside={<Badge kind={d.calendar.mode === 'live' ? 'live' : 'mock'}>{d.calendar.mode === 'live' ? 'Microsoft Graph' : 'Mock'}</Badge>}>
            {d.calendar.events.length ? <ul className="space-y-2">{d.calendar.events.map((e: Json) => (
              <li key={e.id} className="flex justify-between gap-3"><span>{e.subject}</span><span className="text-muted">{String(e.start).slice(0, 16).replace('T', ' ')}</span></li>))}</ul> : <Empty>No events in the next 7 days.</Empty>}
          </Panel>)}
      </div>
      <Panel title="Recent activity" aside={<Badge kind="live">From audit log</Badge>}>
        {d.recent_activity.length ? <ul className="space-y-1">{d.recent_activity.map((a: Json, i: number) => <li key={i} className="flex gap-3"><span className="w-36 shrink-0 text-muted">{a.at.replace('T', ' ')}</span><span>{a.actor}</span><span className="text-muted">{a.action} {a.resource}</span></li>)}</ul> : <Empty>No activity yet.</Empty>}
      </Panel>
    </div>
  )
}
