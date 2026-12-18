import { useEffect, useState, type ComponentType } from 'react'
import { api, hasToken, setToken, type Json } from './api'
import { Btn, ErrorNote, Badge, useAction } from './ui'
import Dashboard from './pages/Dashboard'
import Assistant from './pages/Assistant'
import { Projects, Skills, Mcp } from './pages/Knowledge'
import { M365 } from './pages/M365'
import { Automation, Documents, Reports, Audit, Settings } from './pages/Operations'

const PAGES: { id: string; label: string; perm: string; C: ComponentType<{ me: Json }> }[] = [
  { id: 'dashboard', label: 'Executive Dashboard', perm: 'dashboard', C: Dashboard },
  { id: 'assistant', label: 'AI Assistant', perm: 'ai', C: Assistant },
  { id: 'projects', label: 'Claude Projects', perm: 'projects', C: Projects },
  { id: 'skills', label: 'Skills and Workflows', perm: 'projects', C: Skills },
  { id: 'mcp', label: 'MCP Integrations', perm: 'mcp', C: Mcp },
  { id: 'm365', label: 'Microsoft 365', perm: 'm365', C: M365 },
  { id: 'automation', label: 'Automation Centre', perm: 'automation', C: Automation },
  { id: 'documents', label: 'Document Management', perm: 'documents', C: Documents },
  { id: 'reports', label: 'Reports', perm: 'reports', C: Reports },
  { id: 'audit', label: 'Audit Logs', perm: 'audit', C: Audit },
  { id: 'settings', label: 'Settings', perm: 'settings', C: Settings },
]

function Login({ onDone }: { onDone: (me: Json) => void }) {
  const [email, setEmail] = useState('director@demo.swissbuild.example'); const [password, setPassword] = useState('')
  const a = useAction(async () => { const r = await api.post('/auth/login', { email, password }); setToken(r.token); onDone(r.user); return r })
  const field = 'w-full rounded border border-line bg-navy-950 px-3 py-2'
  return (
    <main className="grid min-h-full place-items-center p-6">
      <form className="w-full max-w-sm rounded-md border border-line bg-panel p-6" onSubmit={e => { e.preventDefault(); a.run() }}>
        <h1 className="text-xl font-semibold">Swiss Build AI Business Assistant</h1>
        <p className="mb-5 text-muted">Intelligent Automation. Better Decisions. Smarter Business.</p>
        <ErrorNote error={a.error} />
        <label className="mb-3 block">Email<input className={field} value={email} onChange={e => setEmail(e.target.value)} autoComplete="username" /></label>
        <label className="mb-4 block">Password<input className={field} type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" /></label>
        <Btn disabled={a.busy || !password}>{a.busy ? 'Signing in…' : 'Sign in'}</Btn>
        <p className="mt-4 text-xs text-muted">Demo accounts use synthetic data. Roles: director@, procurement@, staff@, auditor@ (…@demo.swissbuild.example). Password is set in the seed script; change it before any real use.</p>
      </form>
    </main>
  )
}

export default function App() {
  const [me, setMe] = useState<Json | null>(null); const [ready, setReady] = useState(!hasToken()); const [page, setPage] = useState('dashboard')
  useEffect(() => { if (hasToken()) api.get('/me').then(setMe).catch(() => setToken('')).finally(() => setReady(true)) }, [])
  if (!ready) return null
  if (!me) return <Login onDone={u => api.get('/me').then(setMe).catch(() => setMe(u))} />
  const allowed = PAGES.filter(p => me.permissions?.includes(p.perm))
  const cur = allowed.find(p => p.id === page) ?? allowed[0]
  return (
    <div className="flex min-h-full flex-col md:flex-row">
      <nav aria-label="Main" className="shrink-0 border-b border-line bg-navy-950 md:w-60 md:border-b-0 md:border-r">
        <div className="p-4"><div className="font-semibold">Swiss Build</div><div className="text-xs text-muted">AI Business Assistant</div></div>
        <ul className="flex gap-1 overflow-x-auto px-2 pb-2 md:block md:overflow-visible">
          {allowed.map(p => (
            <li key={p.id}>
              <button onClick={() => setPage(p.id)} aria-current={p.id === cur?.id ? 'page' : undefined}
                className={`w-full whitespace-nowrap rounded px-3 py-2 text-left ${p.id === cur?.id ? 'bg-accent/15 text-white' : 'text-muted hover:text-ink'}`}>{p.label}</button>
            </li>))}
        </ul>
      </nav>
      <div className="min-w-0 flex-1">
        <header className="flex items-center justify-between gap-3 border-b border-line px-6 py-3">
          <h1 className="text-lg font-semibold">{cur?.label}</h1>
          <div className="flex items-center gap-3"><Badge kind="synthetic">Synthetic demo data</Badge>
            <span className="text-muted">{me.name} ({me.role})</span><Btn kind="ghost" onClick={() => { setToken(''); setMe(null) }}>Sign out</Btn></div>
        </header>
        <main className="p-6">{cur && <cur.C me={me} key={cur.id} />}</main>
      </div>
    </div>
  )
}
