import { useId, useState } from 'react'
import { Bookmark, Check } from 'lucide-react'
import { Link } from 'react-router-dom'
import { send } from '../lib/api'
import { Dialog, Feedback } from './ui'

export function EntryForm({ label, entry, onClose, onSaved }) {
  const notesId = useId()
  const [id] = useState(() => entry.id ?? crypto.randomUUID())
  const [title, setTitle] = useState(entry.title)
  const [notes, setNotes] = useState(entry.notes ?? '')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function save(event) {
    event.preventDefault()
    if (!title.trim() || (entry.kind === 'note' && !notes.trim())) {
      setError(entry.kind === 'note' ? 'Enter a title and write your note before saving.' : 'Enter a title before saving.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const values = { title, notes }
      const saved = entry.id
        ? await send(`/workspace/${id}`, values, 'PATCH')
        : await send('/workspace', { ...entry, ...values, id })
      onSaved(saved)
    } catch (failure) { setError(failure.message) }
    finally { setBusy(false) }
  }

  return <Dialog label={label} onClose={() => { if (!busy) onClose() }}>
    <form onSubmit={save}>
      <label className="field"><span>Title</span><input autoFocus required maxLength={120} value={title} disabled={busy} onChange={(event) => setTitle(event.target.value)} /></label>
      <div className="field"><label htmlFor={notesId}>{entry.kind === 'note' ? 'Research note' : 'Observations (optional)'}</label><textarea id={notesId} rows={5} maxLength={5000} value={notes} disabled={busy} required={entry.kind === 'note'} onChange={(event) => setNotes(event.target.value)} /></div>
      <Feedback error={error} />
      <div className="panel-actions mt-4"><button className="button primary" disabled={busy}><Check size={16} />{busy ? 'Saving…' : 'Save entry'}</button><button className="button" type="button" disabled={busy} onClick={onClose}>Cancel</button></div>
    </form>
  </Dialog>
}

export function SaveRecord({ label, entry }) {
  const [open, setOpen] = useState(false)
  const [saved, setSaved] = useState(false)
  return <div className="panel-actions">
    {saved ? <span role="status"><Link className="text-link" to="/research"><Check size={16} />Saved to workspace</Link></span> : <button className="button" type="button" onClick={() => setOpen(true)}><Bookmark size={15} />{label}</button>}
    {open && <EntryForm label={label} entry={entry} onClose={() => setOpen(false)} onSaved={() => { setOpen(false); setSaved(true) }} />}
  </div>
}
