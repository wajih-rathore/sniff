// Folders and reading: the folders Sniff watches, what it is reading now, and the steps a file goes through.
import { useEffect, useState } from 'react'
import { api, type Document, type IndexStatus, type Overview, type WatchInfo } from '../api'
import { inDesktop, native } from '../launcher/native'
import { St, Tile } from '../launcher/parts'
import { about, plural } from '../ui'
import { useNotes, Wait, when } from './InsideParts'

const STEPS = ['Found', 'Text read', 'Searchable', 'Type', 'Details'] as const
// shortcut: "Text read" is taken from status: scans are read with OCR inside it, and the API does not say which files needed OCR
const done = (d: Document) => [true, d.status === 'indexed', d.status === 'indexed', !!d.doc_type, d.facts.length > 0]
const base = (p: string) => p.split(/[\\/]/).filter(Boolean).pop() ?? p

export default function Folders() {
  const [ix, setIx] = useState<IndexStatus | null>(null)
  const [ov, setOv] = useState<Overview | null>(null)
  const [w, setW] = useState<WatchInfo | null>(null)
  const [docs, setDocs] = useState<Document[] | null>(null)
  const [err, setErr] = useState('')
  const [tick, setTick] = useState(0)
  const [path, setPath] = useState('')
  const [ask, setAsk] = useState<{ folder: string; kind: 'again' | 'remove' } | null>(null)
  const { run, Note } = useNotes()
  const refresh = () => setTick((n) => n + 1)
  useEffect(() => {
    api.indexStatus().then(setIx, (e: Error) => setErr(e.message))
    api.overview().then(setOv, () => {})
    api.watched().then(setW, () => {})
    api.documents().then((d) => setDocs(d.filter((x) => x.indexed_at).sort((a, b) => b.indexed_at!.localeCompare(a.indexed_at!)).slice(0, 20)), () => {})
    const t = setTimeout(refresh, 2000)
    return () => clearTimeout(t)
  }, [tick])
  if (!ix) return <Wait err={err} />
  const f = ix.files
  const add = (folder: string) => run('add', api.watch(folder).then((i) => { setW(i); setPath('') }), 'Folder added. Sniff is reading it now')
  const pick = () => native.pickFolder().then((x) => { if (x) add(x) }, (e: Error) => { run('add', Promise.reject(e), '') })
  return (
    <div className="in-reading">
      <div className="in-bar">
        {inDesktop ? <button type="button" className="in-btn" onClick={pick}>Add folder</button> : <>
          <input className="in-filter in-grow" aria-label="Folder path" placeholder="Folder path, for example /home/me/Documents" value={path} onChange={(e) => setPath(e.target.value)} />
          <button type="button" className="in-btn" disabled={!path.trim()} onClick={() => add(path.trim())}>Add folder</button></>}
        <button type="button" className="in-btn" onClick={() => run('pause', (ix.paused ? api.resumeIndex() : api.pauseIndex()).then((s) => { setIx(s); refresh() }), ix.paused ? 'Reading again' : 'Paused. Search keeps working')}>
          {ix.paused ? 'Resume reading' : 'Pause reading'}</button>
        <Note k="add" /><Note k="pause" />
      </div>
      <h2>Watched folders</h2>
      {!w?.folders.length ? <p className="in-empty">No folders yet. Add one and Sniff reads the documents in it.</p> : (
        <div className="in-scroll"><table>
          <thead><tr><th>Folder</th><th className="in-num">Documents</th><th className="in-num">Waiting</th><th className="in-num">Not readable</th><th>Actions</th></tr></thead>
          <tbody>{w.folders.map((fo) => {
            const c = w.counts?.[fo]
            return (
              <tr key={fo}>
                <td className="in-name" title={fo}>{base(fo)}<small className="in-note"> {fo}</small></td>
                <td className="in-num">{c?.files ?? 0}</td><td className="in-num">{c?.waiting ?? 0}</td><td className="in-num">{c?.errors ?? 0}</td>
                <td><div className="in-actions">
                  <button type="button" className="in-btn" onClick={() => run(fo, api.checkFolder(fo).then(refresh), 'Checking for changes')}>Check for changes</button>
                  <button type="button" className="in-btn" onClick={() => setAsk({ folder: fo, kind: 'again' })}>Read all again</button>
                  <button type="button" className="in-btn danger" onClick={() => setAsk({ folder: fo, kind: 'remove' })}>Remove from Sniff</button>
                  <Note k={fo} />
                  {ask?.folder === fo && (
                    <div className="in-confirm" role="alertdialog" aria-label="Confirm">
                      <span>{ask.kind === 'again' ? `Read all ${plural(c?.files ?? 0, 'file', 'files')} in ${base(fo)} again? Details you checked or corrected are kept.`
                        : `${plural(c?.files ?? 0, 'document', 'documents')} leave Sniff. The files on your disk are not touched.`}</span>
                      <button type="button" className="in-btn" autoFocus onClick={() => {
                        setAsk(null)
                        if (ask.kind === 'again') run(fo, api.rereadFolder(fo).then((r) => { refresh(); return r }), (r) => `${plural(r.queued, 'file', 'files')} queued to read again`)
                        else run(fo, api.unwatch(fo).then((i) => { setW(i); refresh(); return i }), (i) => `Removed. ${plural(i.removed, 'document', 'documents')} left Sniff`)
                      }}>{ask.kind === 'again' ? 'Read again' : 'Remove'}</button>
                      <button type="button" className="in-btn" onClick={() => setAsk(null)}>Cancel</button>
                    </div>
                  )}
                </div></td>
              </tr>
            )
          })}</tbody>
        </table></div>
      )}
      <h2>Reading now</h2>
      <div className="in-cards">
        <div><b>{ix.paused ? 'Paused' : ix.running ? 'Reading' : ix.queued ? 'Waiting' : 'Idle'}</b><span>{ix.running ? (ix.current ? base(ix.current) : 'Starting…') : 'Nothing is being read right now'}</span></div>
        <div><b>{ix.running && ix.total ? `${ix.done ?? 0} of ${ix.total}` : '–'}</b><span>This scan{ix.seconds_left != null && ix.running ? `, ${about(ix.seconds_left)} left` : ''}</span></div>
        <div><b>{ix.queued}</b><span>Still to read in detail{ix.folders_waiting ? `, ${plural(ix.folders_waiting, 'folder', 'folders')} waiting` : ''}</span></div>
        <div><b>{ix.errors ?? f?.errors ?? 0}</b><span>Could not be read</span></div>
      </div>
      {f && <p className="in-note">{plural(f.found, 'file', 'files')} found, {f.searchable} searchable, {f.read} fully read{ov ? `, ${plural(ov.documents, 'document', 'documents')} after copies are folded together` : ''}.</p>}
      <h2>Steps a file goes through</h2>
      <ol className="in-steps" aria-label="Steps">{STEPS.map((s) => <li key={s}>{s}{s === 'Text read' && <small> (OCR for scans)</small>}</li>)}</ol>
      <h2>Read most recently</h2>
      {!docs ? <Wait err="" /> : docs.length === 0 ? <p className="in-empty">Nothing has been read yet.</p> : (
        <div className="in-scroll">
          <table>
            <thead><tr><th>Document</th><th>Read</th>{STEPS.map((s) => <th key={s}>{s}</th>)}</tr></thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.id}>
                  <td className="in-name"><span className="in-row"><Tile type={d.doc_type} size="xs" /><span>{d.title || d.name}</span></span></td>
                  <td>{when(d.indexed_at)}</td>
                  {done(d).map((ok, i) => <td key={i}>{ok ? <St kind="ok"><span className="sr">Done</span></St> : <St kind="dim">–</St>}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
