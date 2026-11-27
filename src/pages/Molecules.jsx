import { useEffect, useState } from 'react'
import { Atom, ChevronRight, Search } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { SaveRecord } from '../components/EntryForm'
import { Feedback, Formula, PageHeading, Pending } from '../components/ui'
import { MoleculeViewer } from '../components/MoleculeViewer'
import { api } from '../lib/api'
import { pages } from '../lib/navigation'

function Molecule({ data, theme }) {
  const [view, setView] = useState('3D')
  const display3d = view === '3D' && data.structure
  return <>
    <section className="panel molecule-summary">
      <div className="panel-head"><h2>{data.name}</h2><SaveRecord key={data.slug} label="Save molecule" entry={{ kind: 'molecule', source: data.slug, title: data.name }} /></div>
      <p className="muted">{data.description}</p>
      <dl className="molecule-stats">
        <div><dt>Formula</dt><dd><Formula value={data.formula} /></dd></div>
        <div><dt>Molar mass</dt><dd>{data.weight} <small>g/mol</small></dd></div>
        <div><dt>Atoms</dt><dd>{data.atoms}</dd></div>
        <div><dt>Bonds</dt><dd>{data.bonds}</dd></div>
      </dl>
      <p className="muted text-xs">Counts include hydrogen atoms. Each bonded pair counts once.</p>
    </section>
    <section className="panel">
      <div className="panel-head"><h2>Molecular structure</h2><div className="segmented" role="group" aria-label="Structure view">{['3D', '2D'].map((mode) => <button type="button" key={mode} aria-pressed={(display3d ? '3D' : '2D') === mode} disabled={mode === '3D' && !data.structure} onClick={() => setView(mode)}>{mode}</button>)}</div></div>
      {data.structure && <div hidden={!display3d}><MoleculeViewer structure={data.structure} theme={theme} name={data.name} /></div>}
      {!display3d && <div className="viewer-stage"><img className="molecule-drawing" src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(data.svg[theme])}`} alt={`2D structure of ${data.name}`} /></div>}
      <p className="muted text-xs">{display3d ? `Drag or use arrow keys to rotate. Scroll or pinch to zoom. ${data.structure_source}` : data.structure ? 'RDKit 2D depiction.' : 'A 3D conformer is unavailable. Showing the RDKit 2D depiction.'}</p>
    </section>
    <section className="panel"><h2>Functional groups and motifs</h2>
      {data.groups.length ? <div className="tags mt-3">{data.groups.map((group) => <span className="tag" key={group}>{group}</span>)}</div> : <p className="muted">No matches for the catalog’s functional-group rules.</p>}
      <p className="muted text-xs break-text"><b>SMILES</b> <code>{data.smiles}</code></p>
    </section>
  </>
}

export default function Molecules({ theme }) {
  const page = pages[2]
  const [params, setParams] = useSearchParams()
  const slug = params.get('m') || 'water'
  const [catalog, setCatalog] = useState(null)
  const [catalogError, setCatalogError] = useState('')
  const [search, setSearch] = useState('')
  const [selection, setSelection] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(true)

  useEffect(() => {
    const controller = new AbortController()
    api('/molecules', { signal: controller.signal }).then(setCatalog).catch((failure) => {
      if (!controller.signal.aborted) setCatalogError(failure.message)
    })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    setBusy(true)
    setError('')
    api(`/molecules/${encodeURIComponent(slug)}`, { signal: controller.signal }).then(setSelection).catch((failure) => {
      if (!controller.signal.aborted) { setSelection(null); setError(failure.message) }
    }).finally(() => { if (!controller.signal.aborted) setBusy(false) })
    return () => controller.abort()
  }, [slug])

  const query = search.trim().toLowerCase().replace(/[₀-₉]/g, (char) => char.charCodeAt(0) - 8320)
  const matches = catalog?.filter((molecule) => `${molecule.name} ${molecule.formula}`.toLowerCase().includes(query))

  return <>
    <PageHeading {...page} title={page.label} />
    <div className="tool-layout">
      <nav className="panel tool-nav" aria-label="Molecule catalog"><h2>Molecule catalog</h2>
        <form className="search-form catalog-search" onSubmit={(event) => { event.preventDefault(); if (matches?.length) setParams({ m: matches[0].slug }) }}>
          <Search size={16} /><input type="search" aria-label="Search molecules by name or formula" placeholder="Name or formula" value={search} onChange={(event) => setSearch(event.target.value)} />
        </form>
        {matches?.map((entry) => <Link key={entry.slug} to={`?m=${entry.slug}`} aria-current={entry.slug === slug ? 'true' : undefined}><Atom size={16} /><span className="flex-1">{entry.name}</span><ChevronRight size={13} /></Link>)}
        {!matches && !catalogError && <Pending>Loading catalog…</Pending>}
        {matches?.length === 0 && <p className="muted text-xs px-2 py-3">No molecules match that search.</p>}
        <Feedback error={catalogError} />
      </nav>
      <div className="tool-main" aria-busy={busy}>
        {busy && <Pending>Loading molecule…</Pending>}
        <Feedback error={error} />
        {selection && <div className="tool-main" hidden={busy}><Molecule data={selection} theme={theme} /></div>}
      </div>
    </div>
  </>
}
