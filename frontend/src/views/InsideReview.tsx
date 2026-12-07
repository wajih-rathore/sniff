// Review: the details Sniff is not sure about, one at a time, with the page they came from.
import { useState } from 'react'
import { api, type ReviewItem } from '../api'
import { St, Tile } from '../launcher/parts'
import { label, plural, show } from '../ui'
import { useLoad, useNotes, Wait } from './InsideParts'

export default function Review() {
  const { data, err, set } = useLoad(api.review)
  const [sel, setSel] = useState<number | null>(null)
  const [edit, setEdit] = useState<string | null>(null)
  const { run, Note } = useNotes()
  if (!data) return <Wait err={err} />
  if (!data.length) return <p className="in-empty">Nothing to check. Every detail Sniff read is verified or has been checked by you. <Note k="r" /></p>
  const cur = data.find((r) => r.fact.id === sel) ?? null
  const gone = (r: ReviewItem) => { set(data.filter((x) => x.fact.id !== r.fact.id)); setSel(null); setEdit(null) }
  return (
    <div className="in-split">
      <div className="in-list">
        <p className="in-note">{plural(data.length, 'detail', 'details')} to check <Note k="r" /></p>
        <div className="in-scroll"><table>
          <thead><tr><th>Document</th><th>Detail</th><th>Value</th></tr></thead>
          <tbody>{data.map((r) => (
            <tr key={r.fact.id} className={r.fact.id === sel ? 'sel' : ''}>
              <td className="in-name"><button type="button" className="in-row" aria-pressed={r.fact.id === sel} onClick={() => { setSel(r.fact.id); setEdit(null) }}><Tile type={r.doc_type} size="xs" /><span>{r.title || r.document}</span></button></td>
              <td>{label(r.fact.field)}</td><td>{show(r.fact)}</td>
            </tr>
          ))}</tbody>
        </table></div>
      </div>
      <aside className="in-detail" aria-label="The selected detail">
        {!cur ? <p className="in-empty">Select a detail to see the page it came from.</p> : <>
          <h2>{label(cur.fact.field)}: {show(cur.fact)}</h2>
          <p className="in-note">{cur.title || cur.document}, page {cur.fact.page}</p>
          <St kind="warn">Needs review</St>
          {cur.fact.reason && <p>{cur.fact.reason}</p>}
          <img className="in-strip" alt={`Page ${cur.fact.page} of ${cur.document}, around ${label(cur.fact.field)}`} src={api.cropUrl(cur.fact.file_id, { fact_id: cur.fact.id })} />
          {edit === null ? (
            <div className="in-actions">
              <button type="button" className="in-btn" onClick={() => setEdit(cur.fact.value)}>Correct</button>
              <button type="button" className="in-btn primary" onClick={() => run('r', api.approve(cur.fact.id).then(() => gone(cur)), 'Accepted')}>Accept</button>
              <Note k="r" />
            </div>
          ) : (
            <form className="in-actions" onSubmit={(e) => { e.preventDefault(); run('r', api.correct(cur.fact.id, edit).then(() => gone(cur)), 'Saved') }}>
              <input className="in-filter in-grow" aria-label={`New ${label(cur.fact.field)}`} autoFocus value={edit} onChange={(e) => setEdit(e.target.value)} />
              <button type="submit" className="in-btn primary" disabled={!edit.trim()}>Save</button>
              <button type="button" className="in-btn" onClick={() => setEdit(null)}>Cancel</button>
              <Note k="r" />
            </form>
          )}
        </>}
      </aside>
    </div>
  )
}
