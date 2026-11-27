import { useEffect, useState } from 'react'
import { Atom, BookOpen, ChevronRight, FileText, FlaskConical, Pencil, Plus, Trash2 } from 'lucide-react'
import { EntryForm } from '../components/EntryForm'
import { ExperimentResult } from '../components/ExperimentResult'
import { Dialog, Feedback, Formula, PageHeading, Pending, SectionLink } from '../components/ui'
import { api, formatDate } from '../lib/api'
import { pages } from '../lib/navigation'

const kinds = {
  experiment: { label: 'Experiment', plural: 'Experiments', icon: FlaskConical, tone: 'blue' },
  molecule: { label: 'Molecule', plural: 'Molecules', icon: Atom, tone: 'cyan' },
  note: { label: 'Note', plural: 'Notes', icon: FileText, tone: 'violet' },
}
const blank = { kind: 'note', title: '', notes: '' }

function EntryDetail({ entry, edit, remove }) {
  const snapshot = entry.snapshot
  return <div className="tool-main">
    <section className="panel notebook-detail">
      <div className="panel-head"><div><p className="entry-date">{kinds[entry.kind].label} · {formatDate(entry.created_at)}</p><h2 className="break-text">{entry.title}</h2></div>
        <div className="panel-actions"><button className="button" type="button" onClick={edit}><Pencil size={15} />Edit</button><button className="button danger" type="button" onClick={remove}><Trash2 size={15} />Delete</button></div>
      </div>
      {entry.kind === 'molecule' && <>
        <dl className="molecule-stats">
          <div><dt>Formula</dt><dd><Formula value={snapshot.formula} /></dd></div>
          <div><dt>Molar mass</dt><dd>{snapshot.weight} <small>g/mol</small></dd></div>
          <div><dt>Atoms</dt><dd>{snapshot.atoms}</dd></div><div><dt>Bonds</dt><dd>{snapshot.bonds}</dd></div>
        </dl>
        {snapshot.groups.length > 0 && <div className="tags mt-3">{snapshot.groups.map((group) => <span key={group} className="tag">{group}</span>)}</div>}
        <div className="mt-3"><SectionLink to={`/molecules?m=${encodeURIComponent(snapshot.slug)}`}>View {snapshot.name} in the explorer</SectionLink></div>
      </>}
      {entry.kind === 'experiment' && <div className="mt-4"><h3>Saved inputs</h3><dl className="molecule-stats experiment-stats">
        {snapshot.inputs.map(({ label, value, unit }) => <div key={label}><dt>{label}</dt><dd>{value} <small>{unit}</small></dd></div>)}
      </dl></div>}
      {(entry.notes || entry.kind !== 'note') && <div className="entry-notes">
        {entry.kind !== 'note' && <h3>Observations</h3>}
        <p className="muted break-text">{entry.notes || 'No observations added yet.'}</p>
      </div>}
    </section>
    {entry.kind === 'experiment' && <ExperimentResult result={snapshot} />}
  </div>
}

function DeleteEntry({ entry, onClose, onDeleted }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function remove() {
    setBusy(true)
    setError('')
    try { await api(`/workspace/${entry.id}`, { method: 'DELETE' }); onDeleted(entry.id) }
    catch (failure) { setError(failure.message) }
    finally { setBusy(false) }
  }

  return <Dialog label="Delete entry?" onClose={() => { if (!busy) onClose() }}>
    <p className="muted mt-3 break-text">“{entry.title}” will be removed from your notebook.</p>
    <Feedback error={error} />
    <div className="panel-actions mt-4"><button className="button danger" type="button" disabled={busy} onClick={remove}><Trash2 size={15} />{busy ? 'Deleting…' : 'Delete entry'}</button><button className="button" type="button" disabled={busy} onClick={onClose}>Cancel</button></div>
  </Dialog>
}

export default function Research() {
  const page = pages[5]
  const [entries, setEntries] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [filter, setFilter] = useState('all')
  const [selected, setSelected] = useState('')
  const [editing, setEditing] = useState(null)
  const [deleting, setDeleting] = useState(null)
  const [message, setMessage] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    api('/workspace', { signal: controller.signal }).then(setEntries).catch((failure) => {
      if (!controller.signal.aborted) setLoadError(failure.message)
    })
    return () => controller.abort()
  }, [])

  const visible = entries?.filter(({ kind }) => filter === 'all' || filter === kind) ?? []
  const active = visible.find(({ id }) => id === selected) ?? visible[0]

  function saved(entry) {
    setEntries((current) => [entry, ...(current ?? []).filter(({ id }) => id !== entry.id)])
    setEditing(null)
    setSelected(entry.id)
    setFilter('all')
    setMessage('Entry saved.')
  }

  function deleted(id) {
    setEntries((current) => (current ?? []).filter((entry) => entry.id !== id))
    setDeleting(null)
    setMessage('Entry deleted.')
  }

  return <>
    <PageHeading {...page} title={page.label} actions={<button className="button primary" type="button" disabled={!entries} onClick={() => setEditing(blank)}><Plus size={16} />New note</button>} />
    {import.meta.env.VITE_HOSTED_WORKSPACE === 'true' && <p className="muted text-xs">This browser keeps access to your notebook with a cookie. Clearing site cookies opens a new notebook.</p>}
    <Feedback error={loadError}>{message}</Feedback>
    <div className="tool-layout mt-4">
      <section className="panel tool-nav notebook-list"><h2><BookOpen size={16} />Notebook</h2>
        <div className="notebook-filters" role="group" aria-label="Filter notebook entries">
          {[['all', 'All'], ...Object.entries(kinds).map(([key, item]) => [key, item.plural])].map(([key, label]) => <button type="button" key={key} aria-pressed={filter === key} onClick={() => setFilter(key)}>{label}</button>)}
        </div>
        {!entries && !loadError && <Pending>Loading notebook…</Pending>}
        {visible.map((entry) => { const { icon: Icon, tone } = kinds[entry.kind]; return <button className="notebook-entry" type="button" key={entry.id} aria-current={active?.id === entry.id ? 'true' : undefined} onClick={() => { setSelected(entry.id); setMessage('') }}>
          <span className={`row-icon ${tone}`}><Icon size={16} /></span><span className="row-info"><strong className="break-text">{entry.title}</strong><small>{formatDate(entry.updated_at)}</small></span><ChevronRight size={14} />
        </button> })}
        {entries && !visible.length && <p className="muted text-xs px-2 py-3">{entries.length ? 'No entries match this filter.' : 'Your notebook is empty.'}</p>}
      </section>
      {active ? <EntryDetail entry={active} edit={() => setEditing(active)} remove={() => setDeleting(active)} /> : entries && <section className="panel">
        <h2>{entries.length ? 'No matching entries' : 'Start your notebook'}</h2><p className="muted">{entries.length ? 'Choose another filter to see more entries.' : 'Write a note, or save a molecule or experiment as you explore.'}</p>
        {!entries.length && <div className="flex flex-wrap gap-4 mt-4"><SectionLink to="/lab">Open Virtual Lab</SectionLink><SectionLink to="/molecules">Explore molecules</SectionLink></div>}
      </section>}
    </div>
    {editing && <EntryForm label={editing.id ? 'Edit entry' : 'New research note'} entry={editing} onClose={() => setEditing(null)} onSaved={saved} />}
    {deleting && <DeleteEntry entry={deleting} onClose={() => setDeleting(null)} onDeleted={deleted} />}
  </>
}
