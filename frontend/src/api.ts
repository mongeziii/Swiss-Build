export type Json = Record<string, any>

let token = sessionStorage.getItem('sb_token') ?? ''
export const setToken = (t: string) => { token = t; t ? sessionStorage.setItem('sb_token', t) : sessionStorage.removeItem('sb_token') }
export const hasToken = () => !!token

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) { super(message); this.status = status }
}

async function req(method: string, path: string, body?: unknown): Promise<Response> {
  const r = await fetch('/api' + path, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: 'Bearer ' + token } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!r.ok) {
    let msg = r.statusText
    try { const j = await r.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail) } catch { /* keep status text */ }
    if (r.status === 401) setToken('')
    throw new ApiError(r.status, msg)
  }
  return r
}

export const api = {
  get: async (p: string): Promise<any> => (await req('GET', p)).json(),
  post: async (p: string, b?: unknown): Promise<any> => (await req('POST', p, b ?? {})).json(),
  patch: async (p: string, b: unknown): Promise<any> => (await req('PATCH', p, b)).json(),
  download: async (p: string, filename: string) => {
    const blob = await (await req('GET', p)).blob()
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = filename; a.click(); URL.revokeObjectURL(a.href)
  },
}

export const zar = (v: number) => 'R ' + Math.round(v).toLocaleString('en-ZA')
