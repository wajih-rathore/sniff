// Small pieces the Inside Sniff tabs share.
import { useCallback, useEffect, useState } from 'react'

export const when = (t: string | null) => (t ? new Date(t).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : 'Not yet')
export const day = (t: string) => new Date(t + 'T00:00').toLocaleDateString([], { dateStyle: 'medium' })

/** Loads once (and again on reload()); a failure becomes a plain message instead of the table. */
export function useLoad<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null)
  const [err, setErr] = useState('')
  const reload = useCallback(() => { load().then(setData, (e: Error) => setErr(e.message)) }, []) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(reload, [reload])
  return { data, err, reload, set: setData }
}
export const Wait = ({ err }: { err: string }) => <p className="in-empty" role={err ? 'alert' : 'status'}>{err ? `Could not load this: ${err}` : 'Loading…'}</p>

/** A short inline result for each write: "Working…", then the done text or the back end's own error. Keyed, so one tab can hold several. */
export function useNotes() {
  const [notes, setNotes] = useState<Record<string, { text: string; bad: boolean }>>({})
  const put = (k: string, text: string, bad = false) => setNotes((n) => ({ ...n, [k]: { text, bad } }))
  const run = <T,>(k: string, p: Promise<T>, ok: string | ((r: T) => string)) => {
    put(k, 'Working…')
    return p.then((r) => { put(k, typeof ok === 'function' ? ok(r) : ok); return r }, (e: Error) => { put(k, e.message || 'That did not work', true); return undefined })
  }
  const Note = ({ k }: { k: string }) => notes[k] ? <span className={`in-result${notes[k].bad ? ' bad' : ''}`} role={notes[k].bad ? 'alert' : 'status'}>{notes[k].text}</span> : null
  return { run, Note }
}
