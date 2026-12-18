import { useEffect, useState } from 'react'
import { api, type Json } from '../api'
import { Badge, Btn, Empty, ErrorNote, Panel, Table, useAction } from '../ui'

function useLoad(path: string) {
  const [data, setData] = useState<Json | null>(null); const [error, setError] = useState('')
  useEffect(() => { api.get(path).then(setData).catch(e => setError(e.message)) }, [path])
  return { data, error }
}

export function Projects(_: { me: Json }) {
  const { data, error } = useLoad('/projects'); const [open, setOpen] = useState<string>('')
  const k = useAction((key: string) => api.get(`/projects/${key}/knowledge`))
  return (
    <div className="space-y-5">
      <ErrorNote error={error} />
      <p className="max-w-3xl rounded border border-mock/40 bg-mock/10 px-3 py-2 text-mock">These are application-managed project definitions that show how departments would be organised. They are not native Claude Projects, which are created in claude.ai (see docs/CLAUDE_PROJECTS_GUIDE.md).</p>
      <div className="grid gap-4 lg:grid-cols-2">
        {data?.projects.map((p: Json) => (
          <Panel key={p.key} title={p.name} aside={<Badge kind="synthetic">{p.roles.join(', ')}</Badge>}>
            <p className="mb-2 text-muted">{p.objective}</p>
            <p className="mb-2"><span className="text-muted">Instructions: </span>{p.instructions}</p>
            <ul className="mb-3 list-disc pl-5 text-muted">{p.prompts.map((x: string) => <li key={x}>{x}</li>)}</ul>
            <Btn kind="ghost" onClick={() => { setOpen(p.key); k.run(p.key) }}>Show knowledge</Btn>
            {open === p.key && k.data && <div className="mt-3 border-t border-line pt-3"><p className="mb-2 text-muted">{k.data.isolation}</p>
              {k.data.documents.length ? <ul>{k.data.documents.map((d: Json) => <li key={d.id}>{d.title} <Badge kind="offline">{d.classification}</Badge></li>)}</ul> : <Empty>No documents visible for your role.</Empty>}</div>}
          </Panel>))}
      </div>
      <ErrorNote error={k.error} />
    </div>
  )
}

export function Skills(_: { me: Json }) {
  const { data, error } = useLoad('/skills')
  return (
    <div className="space-y-5">
      <ErrorNote error={error} />
      {data && <p className="max-w-3xl rounded border border-line px-3 py-2 text-muted">{data.note}</p>}
      <div className="grid gap-4 lg:grid-cols-2">
        {data?.native_skills.map((s: Json) => (
          <Panel key={s.name} title={s.name} aside={<Badge kind="live">SKILL.md folder</Badge>}>
            <p>{s.description}</p><p className="mt-2 font-mono text-xs text-muted">{s.path}</p>
          </Panel>))}
      </div>
    </div>
  )
}

export function Mcp(_: { me: Json }) {
  const { data, error } = useLoad('/mcp'); const [copied, setCopied] = useState(false)
  const cfg = data ? JSON.stringify(data.claude_desktop_config, null, 2) : ''
  return (
    <div className="space-y-5">
      <ErrorNote error={error} />
      {data && <>
        <Panel title="Tools" aside={<Badge kind="live">{data.server}</Badge>}>
          <Table head={['Tool', 'Type', 'Permission', 'What it does']} rows={data.tools.map((t: Json) => [<code key="n">{t.name}</code>,
            <Badge key="t" kind={t.type === 'read-only' ? 'live' : t.type === 'approval required' ? 'pending' : 'offline'}>{t.type}</Badge>, t.permission, t.description])} />
        </Panel>
        <Panel title="Connect to Claude Desktop" aside={<Btn kind="ghost" onClick={() => { navigator.clipboard.writeText(cfg); setCopied(true) }}>{copied ? 'Copied' : 'Copy config'}</Btn>}>
          <p className="mb-2 text-muted">Add this to claude_desktop_config.json, then restart Claude Desktop. MCP_ROLE controls which tools the connection may use.</p>
          <pre className="overflow-x-auto rounded bg-navy-950 p-3 text-xs">{cfg}</pre>
        </Panel></>}
    </div>
  )
}
