import { useEffect, useState, type ReactNode } from 'react'
import { BASE, DESKTOP, MOCK } from '../api'

type Setup = {
  servers: boolean // the embedding server answers (the chat model is optional, in Settings > AI)
  ready: boolean // the embedding model is on disk
  folder: string
  models: { name: string; size: number; have: number }[]
  running: boolean
  error: string | null
}

const mb = (n: number) => Math.round(n / 1e6)
const MAC = /Mac/.test(navigator.userAgent)
const WIN = /Windows/.test(navigator.userAgent)
// where the desktop app keeps its logs (config.app_home in the back end, home() in the shell)
const LOGS = WIN ? '%LOCALAPPDATA%\\Sniff\\logs' : MAC ? '~/Library/Application Support/Sniff/logs' : '~/.local/share/sniff/logs'
const TRAY = MAC ? 'its icon in the menu bar' : WIN ? 'its icon in the tray (bottom right; Windows 11 may hide it behind the ^ arrow)' : 'its tray icon'

// Desktop app only: on first run, download the search model; on every start, wait until its server answers.
// The dev back end has no /setup route, so in the browser this shows the app straight away.
export default function SetupGate({ children }: { children: ReactNode }) {
  const [s, setS] = useState<Setup | null>(null)
  const [done, setDone] = useState(MOCK)
  const [err, setErr] = useState('')
  const [slow, setSlow] = useState(false) // stuck starting for a minute: say what to do
  const phase = !s ? 'start' : !s.ready ? 'download' : 'server' // a download may take long; starting should not

  useEffect(() => {
    if (done) return
    let live = true
    const tick = () =>
      fetch(`${BASE}/setup`)
        .then(async (r) => {
          if (!r.ok) return live && setDone(true)
          const v: Setup = await r.json()
          if (live) v.servers ? setDone(true) : setS(v)
        })
        .catch(() => live && !DESKTOP && setDone(true)) // the desktop back end needs a few seconds to start
    tick()
    const t = setInterval(tick, 1000)
    return () => { live = false; clearInterval(t) }
  }, [done])

  useEffect(() => {
    setSlow(false)
    if (done || phase === 'download') return
    const t = setTimeout(() => setSlow(true), 60_000)
    return () => clearTimeout(t)
  }, [done, phase])

  if (done) return children

  const download = () => fetch(`${BASE}/setup/download`, { method: 'POST' }).catch(() => setErr(`Sniff could not start the download. Quit Sniff from ${TRAY} and open it again.`))
  const total = s ? s.models.reduce((a, m) => a + m.size, 0) : 0
  const have = s ? s.models.reduce((a, m) => a + m.have, 0) : 0
  const error = err || s?.error
  return (
    <div className="mx-auto max-w-[520px] px-6 pt-[18vh]">
      <h1 className="mb-2 text-[15px] font-semibold">Sniff</h1>
      {!s && <p className="text-[13px] text-muted">Starting…</p>}
      {s?.ready && <p className="text-[13px] text-muted">Starting the search model. This takes a few seconds.</p>}
      {s && !s.ready && (
        <>
          <p className="text-[13px] text-muted">
            Sniff is getting ready. It downloads its search model and its reader for scans and photos, {mb(total)} MB, once. This needs the
            internet and usually takes a minute or a few. After that Sniff works without the internet, and your documents never leave this computer.
          </p>
          {s.running || have > 0 ? (
            <div className="mt-5">
              <div className="h-1.5 overflow-hidden rounded bg-line">
                <div className="h-full bg-accent transition-[width]" style={{ width: `${Math.round((have / total) * 100)}%` }} />
              </div>
              <div className="mt-2 text-[12px] text-muted">{mb(have)} of {mb(total)} MB{s.running ? '' : ', paused'}</div>
            </div>
          ) : null}
          {!s.running && (
            <button onClick={download} className="mt-5 h-9 rounded-md bg-accent px-3 text-[13px] text-bg">
              {have > 0 ? 'Resume download' : 'Download'}
            </button>
          )}
        </>
      )}
      {error && <p className="mt-3 text-[13px] text-danger">{error}</p>}
      {slow && (
        <p className="mt-3 text-[13px] text-danger" role="alert">
          Sniff is taking longer than usual to start. Quit Sniff from {TRAY} and open it again. If it still does not start, the details are in{' '}
          <span className="break-all">{LOGS}</span>.
        </p>
      )}
    </div>
  )
}
