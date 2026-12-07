// "Inside Sniff": a full-size window that shows what Sniff does with your files. Every number comes from the back end.
import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { api, type AiLogEntry, type Document, type McpLogEntry, type UpcomingItem } from '../api'
import { inDesktop, native } from '../launcher/native'
import { St, Tile } from '../launcher/parts'
import { label, plural, show, typeName } from '../ui'
import Folders from './InsideFolders'
import { day, useLoad, useNotes, Wait, when } from './InsideParts'
import Review from './InsideReview'
import Settings from './InsideSettings'
import './inside.css'

const TABS = ['Overview', 'Documents', 'Folders & reading', 'Review', 'AI activity', 'Agent activity', 'Upcoming', 'Settings'] as const
type Tab = (typeof TABS)[number]

export default function Inside() {
  const [tab, setTab] = useState<Tab>('Overview')
  const refs = useRef<(HTMLButtonElement | null)[]>([])
  const move = (e: KeyboardEvent, i: number) => {
    const n = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : e.key === 'Home' ? 0 : e.key === 'End' ? TABS.length - 1 : null
    if (n === null) return
    e.preventDefault()
    const j = (n + TABS.length) % TABS.length
    setTab(TABS[j]); refs.current[j]?.focus()
  }
  return (
    <div className="inside">
      <header className="in-head">
        <h1>Inside Sniff</h1>
        <p>What Sniff has read, what it is doing now, and every call it makes to AI or to an agent.</p>
      </header>
      <div className="in-tabs" role="tablist" aria-label="Inside Sniff">
        {TABS.map((t, i) => (
          <button key={t} ref={(el) => { refs.current[i] = el }} type="button" role="tab" id={`tab-${i}`} aria-selected={tab === t} aria-controls={`panel-${i}`}
            tabIndex={tab === t ? 0 : -1} onClick={() => setTab(t)} onKeyDown={(e) => move(e, i)}>{t}</button>
        ))}
      </div>
      {TABS.map((t, i) => tab === t && (
        <section key={t} className="in-panel" role="tabpanel" id={`panel-${i}`} aria-labelledby={`tab-${i}`}>
          {t === 'Overview' ? <Overview go={setTab} /> : t === 'Documents' ? <Documents /> : t === 'Folders & reading' ? <Folders /> : t === 'Review' ? <Review />
            : t === 'AI activity' ? <AiActivity /> : t === 'Agent activity' ? <AgentActivity /> : t === 'Upcoming' ? <Upcoming /> : <Settings />}
        </section>
      ))}
    </div>
  )
}

function Documents() {
  const { data, err, set } = useLoad(api.documents)
  const { run, Note } = useNotes()
  const [q, setQ] = useState('')
  const [sel, setSel] = useState<number | null>(null)
  const [open, setOpen] = useState<Document | null>(null)
  const [factId, setFactId] = useState<number | null>(null)
  useEffect(() => { if (sel !== null) api.document(sel).then((d) => { setOpen(d); setFactId(d.facts[0]?.id ?? null) }, () => setOpen(null)) }, [sel])
  if (!data) return <Wait err={err} />
  const rows = data.filter((d) => `${d.name} ${d.title} ${typeName(d.doc_type)}`.toLowerCase().includes(q.trim().toLowerCase()))
  const fact = open?.facts.find((f) => f.id === factId)
  return (
    <div className="in-split">
      <div className="in-list">
        <input className="in-filter" type="search" placeholder="Filter by name or type" aria-label="Filter documents" value={q} onChange={(e) => setQ(e.target.value)} />
        <p className="in-note">{plural(rows.length, 'document', 'documents')}{q && ` of ${data.length}`}</p>
        <div className="in-scroll">
          <table>
            <thead><tr><th>Name</th><th>Type</th><th>Status</th><th>Indexed</th><th className="in-num">Details</th></tr></thead>
            <tbody>
              {rows.map((d) => (
                <tr key={d.id} className={d.id === sel ? 'sel' : ''}>
                  <td className="in-name"><button type="button" className="in-row" aria-pressed={d.id === sel} onClick={() => setSel(d.id)}><Tile type={d.doc_type} size="xs" /><span>{d.title || d.name}</span></button></td>
                  <td>{typeName(d.doc_type)}</td>
                  <td>{d.status === 'indexed' ? <St kind="ok">Searchable</St> : d.status === 'error' ? <St kind="warn">Could not read</St> : <St kind="dim">Waiting</St>}</td>
                  <td>{when(d.indexed_at)}</td>
                  <td className="in-num">{d.facts.length}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!rows.length && <p className="in-empty">No documents match.</p>}
        </div>
      </div>
      <aside className="in-detail" aria-label="Details of the selected document">
        {!open ? <p className="in-empty">Select a document to see the details Sniff took from it.</p> : <>
          <h2>{open.title || open.name}</h2>
          <p className="in-note">{open.path}</p>
          {open.facts.length === 0 ? <p className="in-empty">Sniff found no details in this document.</p> : (
            <table>
              <thead><tr><th>Detail</th><th>Value</th><th>Status</th><th className="in-num">Page</th></tr></thead>
              <tbody>
                {open.facts.map((f) => (
                  <tr key={f.id} className={f.id === factId ? 'sel' : ''}>
                    <td><button type="button" className="in-row" aria-pressed={f.id === factId} onClick={() => setFactId(f.id)}>{label(f.field)}</button></td>
                    <td>{show(f)}</td>
                    <td>{f.status === 'needs_review' ? <St kind="warn">Needs review</St> : <St kind="ok">{f.status === 'verified' ? 'Verified' : label(f.status)}</St>}</td>
                    <td className="in-num">{f.page}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="in-actions">
            <button type="button" className="in-btn" onClick={() => run('d', native.openFile(open.id, open.path, fact?.page ?? 1), 'Opened')}>Open</button>
            <button type="button" className="in-btn" disabled={!inDesktop} title={inDesktop ? undefined : 'Available in the desktop app'} onClick={() => run('d', native.reveal(open.path), 'Shown in your folder')}>Show in folder</button>
            <button type="button" className="in-btn" onClick={() => run('d', api.reread(open.id).then((d) => { setOpen(d); set(data.map((x) => (x.id === d.id ? d : x))) }), 'Read again: done')}>Read again</button>
            <Note k="d" />
          </div>
          {fact && <img className="in-strip" alt={`Page ${fact.page} of ${open.name}, around ${label(fact.field)}`} src={api.cropUrl(open.id, { fact_id: fact.id, page: fact.page })} />}
        </>}
      </aside>
    </div>
  )
}

const pct = (xs: number[], p: number) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.min(s.length - 1, Math.ceil(p * s.length) - 1)] : 0 }
const secs = (ms: number) => (ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`)

function AiActivity() {
  const { data, err } = useLoad<AiLogEntry[]>(api.aiLog)
  if (!data) return <Wait err={err} />
  if (!data.length) return <p className="in-empty">No AI calls yet. AI is off, or nothing has needed it.</p>
  const ms = data.map((e) => e.ms)
  const cost = data.reduce((n, e) => n + (e.cost_usd ?? 0), 0)
  const billed = data.some((e) => e.cost_usd === null)
  return (
    <>
      <p className="in-note" role="status">
        {plural(data.length, 'call', 'calls')}, median {secs(pct(ms, 0.5))}, 95th percentile {secs(pct(ms, 0.95))}, cost ${cost.toFixed(2)}{billed && ' plus what the provider bills per token'}, {plural(data.filter((e) => e.error).length, 'error', 'errors')}.
      </p>
      <div className="in-scroll"><table className="in-ai">
        <thead><tr><th>Time</th><th>Task</th><th>Provider</th><th>Model</th><th className="in-num">Time taken</th><th className="in-num">Tokens in</th><th className="in-num">Tokens out</th><th className="in-num">Cost</th><th>Result</th></tr></thead>
        <tbody>{data.map((e, i) => (
          <tr key={i}>
            <td>{when(e.time)}</td><td>{e.prompt}</td><td>{e.provider}</td><td>{e.model}</td><td className="in-num">{secs(e.ms)}</td>
            <td className="in-num">{e.tokens_in ?? '–'}</td><td className="in-num">{e.tokens_out ?? '–'}</td>
            <td className="in-num">{e.cost_usd === null ? 'Billed by provider' : `$${e.cost_usd.toFixed(2)}`}</td>
            <td>{e.error ? <St kind="warn">{e.error}</St> : <St kind="ok">Done</St>}</td>
          </tr>
        ))}</tbody>
      </table></div>
    </>
  )
}

function AgentActivity() {
  const { data, err } = useLoad<McpLogEntry[]>(api.mcpLog)
  if (!data) return <Wait err={err} />
  if (!data.length) return <p className="in-empty">No agent has asked Sniff anything yet.</p>
  return (
    <div className="in-scroll"><table>
      <thead><tr><th>Time</th><th>Tool</th><th>Arguments</th><th className="in-num">Documents</th><th>Result</th></tr></thead>
      <tbody>{data.map((e, i) => (
        <tr key={i}>
          <td>{when(e.time)}</td><td>{e.tool}</td><td className="in-args"><code>{Object.entries(e.args).map(([k, v]) => `${k}: ${typeof v === 'string' ? v : JSON.stringify(v)}`).join(', ') || '–'}</code></td>
          <td className="in-num">{e.ids.length}</td><td>{e.refused ? <St kind="warn">Refused</St> : <St kind="ok">Answered</St>}</td>
        </tr>
      ))}</tbody>
    </table></div>
  )
}

function Upcoming() {
  const { data, err } = useLoad<UpcomingItem[]>(api.upcoming)
  const titles = useLoad(api.documents).data // the API names the file only; a document's title comes from its own record
  if (!data) return <Wait err={err} />
  const title = (u: UpcomingItem) => titles?.find((d) => d.id === u.fact.file_id)?.title || u.document
  if (!data.length) return <p className="in-empty">Nothing expires or falls due in the next 60 days.</p>
  return (
    <div className="in-scroll"><table>
      <thead><tr><th>Date</th><th>Document</th><th>What happens</th><th className="in-num">Days left</th></tr></thead>
      <tbody>{data.map((u) => (
        <tr key={u.fact.id}>
          <td>{day(u.fact.value)}</td><td>{title(u)}</td>
          <td>{/pay|due/i.test(u.fact.field) ? 'Payment due' : /expir/i.test(u.fact.field) ? 'Expires' : label(u.fact.field)}</td>
          <td className="in-num">{u.days_left < 0 ? `${-u.days_left} overdue` : u.days_left}</td>
        </tr>
      ))}</tbody>
    </table></div>
  )
}

const today = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d }
const sinceMidnight = (xs: { time: string }[]) => xs.filter((x) => new Date(x.time) >= today()).length

function Overview({ go }: { go: (t: Tab) => void }) {
  const ov = useLoad(api.overview), ai = useLoad(api.aiLog), ag = useLoad(api.mcpLog)
  if (!ov.data) return <Wait err={ov.err} />
  const o = ov.data
  const types = Object.entries(o.by_type).sort((a, b) => b[1] - a[1]), max = Math.max(1, ...types.map(([, n]) => n))
  const Card = ({ to, big, text, children }: { to: Tab; big: string | number; text: string; children?: React.ReactNode }) => (
    <button type="button" className="in-card in-stat" onClick={() => go(to)}><b>{big}</b><span>{text}</span>{children}<small>Open {to}</small></button>
  )
  return (
    <div className="in-overview">
      <Card to="Folders & reading" big={o.total_files} text={`files read${o.errors ? `, ${o.errors} could not be read` : ''}`} />
      <Card to="Review" big={o.needs_review} text="details to check" />
      <Card to="Upcoming" big={o.expiring['30']} text={`expire in 30 days, ${o.expiring['60']} in 60, ${o.expiring['90']} in 90`} />
      <Card to="Documents" big={o.conflicts} text="copies that disagree" />
      <Card to="AI activity" big={ai.data ? sinceMidnight(ai.data) : '–'} text="AI calls today" />
      <Card to="Agent activity" big={ag.data ? sinceMidnight(ag.data) : '–'} text="agent calls today" />
      <button type="button" className="in-card in-types" onClick={() => go('Documents')} aria-label={`Documents by type. Open Documents`}>
        <b>{plural(o.documents, 'document', 'documents')}</b>
        <ul>{types.map(([t, n]) => <li key={t}><span>{label(typeName(t, n))}</span><i style={{ width: `${(n / max) * 100}%` }} /><em>{n}</em></li>)}</ul>
      </button>
    </div>
  )
}
