// Settings: AI, agent access, hotkey, start when you sign in, Google Calendar. Controls that need the desktop app say so in a browser.
import { useEffect, useState, type KeyboardEvent } from 'react'
import { api, type AiPreview, type McpSettings } from '../api'
import { inDesktop, native } from '../launcher/native'
import { label, typeName } from '../ui'
import { useLoad, useNotes, Wait } from './InsideParts'

const PROVIDERS: Record<string, string> = { off: 'Off', local: 'This laptop', anthropic: 'Anthropic', openai: 'Another OpenAI-compatible server' }
const DESKTOP = 'Available in the desktop app'

function AiSection() {
  const { data, err } = useLoad(api.aiSettings)
  const [q, setQ] = useState('When does my passport expire?')
  const [pv, setPv] = useState<AiPreview | null>(null)
  const { run, Note } = useNotes()
  if (!data) return <Wait err={err} />
  const remote = data.provider === 'anthropic' || data.provider === 'openai'
  return (
    <section className="in-card" aria-labelledby="s-ai">
      <h2 id="s-ai">AI</h2>
      <dl className="in-dl">
        <dt>Provider</dt><dd>{PROVIDERS[data.provider] ?? data.provider}</dd>
        <dt>Model</dt><dd>{data.model || data.default_model || 'None'}</dd>
        <dt>Key</dt><dd>{remote ? (data.key_saved ? 'Saved on this laptop' : 'No key saved yet') : 'Not needed'}</dd>
      </dl>
      <div className="in-actions">
        <button type="button" className="in-btn" onClick={() => run('t', api.aiTest().then((r) => { if (!r.ok) throw new Error(r.error || 'The test failed') }), 'Working: the provider answered')}>Test</button>
        <Note k="t" />
      </div>
      <h3>What would be sent</h3>
      <div className="in-actions">
        <input className="in-filter in-grow" aria-label="A question to preview" value={q} onChange={(e) => setQ(e.target.value)} />
        <button type="button" className="in-btn" disabled={!q.trim()} onClick={() => run('p', api.aiPreview({ question: q.trim() }).then(setPv), 'Shown below')}>Show</button>
        <Note k="p" />
      </div>
      {pv && <div className="in-preview">
        <p className="in-note">{pv.leaves_laptop ? 'This would leave this laptop.' : 'This stays on this laptop.'}{pv.note ? ` ${pv.note}` : ''}</p>
        {pv.calls.length === 0 && <p className="in-note">Nothing would be sent.</p>}
        {pv.calls.map((c, i) => <div key={i}><b>{label(c.purpose)}</b>{c.messages.map((m, j) => <pre key={j}><i>{label(m.role)}</i>{'\n'}{m.content}</pre>)}</div>)}
      </div>}
    </section>
  )
}

function AgentSection() {
  const { data, err, set } = useLoad(api.mcpSettings)
  const { run, Note } = useNotes()
  if (!data) return <Wait err={err} />
  const save = (enabled: boolean, allow: McpSettings['allow']) => run('m', api.saveMcp(enabled, allow).then(set), 'Saved')
  const flip = (t: string) => { const allow = { ...data.allow }; if ((allow[t] ?? []).length) delete allow[t]; else allow[t] = data.fields[t]; save(data.enabled, allow) }
  return (
    <section className="in-card" aria-labelledby="s-agent">
      <h2 id="s-agent">Agent access</h2>
      <label className="in-check"><input type="checkbox" checked={data.enabled} disabled={data.env_override} onChange={() => save(!data.enabled, data.allow)} /> Let agents such as Claude search my documents</label>
      {data.env_override && <p className="in-note">SNIFF_MCP_ALLOW is set on this computer, so these switches do nothing.</p>}
      <p className="in-note">Document types an agent may read</p>
      <div className="in-checks">{Object.keys(data.fields).map((t) => (
        <label key={t} className="in-check"><input type="checkbox" checked={(data.allow[t] ?? []).length > 0} disabled={data.env_override} onChange={() => flip(t)} /> {typeName(t)}</label>
      ))}</div>
      <Note k="m" />
      <h3>Connect an agent</h3>
      <p className="in-note">For Claude Code, run this once</p>
      <pre>{data.connect.claude_code}</pre>
      <p className="in-note">For Claude Desktop and Cursor, add this to their settings</p>
      <pre>{JSON.stringify(data.connect.config, null, 2)}</pre>
    </section>
  )
}

function Device() {
  const [hotkey, setHotkey] = useState<string | null>(null)
  const [hint, setHint] = useState<string | null>(null)
  const [auto, setAuto] = useState<boolean | null>(null)
  const [cal, setCal] = useState<boolean | null>(null)
  const { run, Note } = useNotes()
  useEffect(() => {
    native.hotkey().then(setHotkey, () => {}); native.hotkeyNote().then(setHint, () => {}); native.autostart().then(setAuto, () => {})
    api.calendarStatus().then((c) => setCal(c.connected), () => {})
  }, [])
  const capture = (e: KeyboardEvent) => {
    if (e.key === 'Tab') return
    e.preventDefault()
    if (['Control', 'Alt', 'Shift', 'Meta'].includes(e.key)) return
    if (!e.ctrlKey && !e.altKey && !e.metaKey) return run('h', Promise.reject(new Error('Use Ctrl, Alt or Win together with a key')), '')
    const combo = [e.ctrlKey && 'Ctrl', e.altKey && 'Alt', e.shiftKey && 'Shift', e.metaKey && 'Super', e.key === ' ' ? 'Space' : e.key.length === 1 ? e.key.toUpperCase() : e.key].filter(Boolean).join('+')
    run('h', native.setHotkey(combo).then(() => setHotkey(combo)), `Saved: the hotkey is now ${combo}`)
  }
  return <>
    <section className="in-card" aria-labelledby="s-hot">
      <h2 id="s-hot">Hotkey</h2>
      <div className="in-actions">
        <input className="in-filter" readOnly aria-label="Hotkey: click here and press the new shortcut" disabled={!inDesktop} value={inDesktop ? hotkey ?? '' : ''} placeholder={inDesktop ? 'Click, then press the new shortcut' : DESKTOP} onKeyDown={capture} />
        <Note k="h" />
      </div>
      <p className="in-note">{hint ?? (inDesktop ? 'Opens Sniff from any app' : DESKTOP)}</p>
    </section>
    <section className="in-card" aria-labelledby="s-auto">
      <h2 id="s-auto">Start when I sign in</h2>
      <label className="in-check"><input type="checkbox" checked={!!auto} disabled={!inDesktop || auto === null} onChange={() => run('a', native.setAutostart(!auto).then(() => setAuto(!auto)), 'Saved')} /> Start Sniff when I sign in</label>
      {!inDesktop && <p className="in-note">{DESKTOP}</p>}
      <Note k="a" />
    </section>
    <section className="in-card" aria-labelledby="s-cal">
      <h2 id="s-cal">Google Calendar</h2>
      <p>{cal ? 'Connected.' : "Uses Google's own page, no setup. Sniff fills in the event and you click Save there."}</p>
    </section>
  </>
}

export default function Settings() {
  return <div className="in-settings"><AiSection /><AgentSection /><Device /></div>
}
