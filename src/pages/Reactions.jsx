import { useEffect, useState } from 'react'
import { ArrowRight, BookOpen, Scale } from 'lucide-react'
import { Feedback, Formula, PageHeading, Pending } from '../components/ui'
import { api, send } from '../lib/api'
import { pages } from '../lib/navigation'

function Terms({ values }) {
  return values.map(({ coefficient, formula }, index) => <span className="equation-term" key={formula}>
    {index > 0 && <span className="equation-plus">+</span>}
    <span className="equation-formula">{coefficient !== 1 && <b>{coefficient}</b>}<Formula value={formula} /></span>
  </span>)
}

function ReactionResult({ result }) {
  return <section className="panel reaction-result" aria-live="polite">
    <div className="panel-head"><h2>Balanced equation</h2><span className="tag amber">{result.type}</span></div>
    <div className="equation-display">
      <div><small>Reactants</small><div><Terms values={result.reactants} /></div></div>
      <ArrowRight className="equation-arrow" size={24} aria-label="yields" role="img" />
      <div><small>Products</small><div><Terms values={result.products} /></div></div>
    </div>
    <p className="muted">{result.explanation}</p>
    <h3 className="mt-4">Atom count on each side</h3>
    <table className="data-table"><thead><tr><th>Element</th><th>Reactants</th><th>Products</th></tr></thead><tbody>
      {result.elements.map(({ symbol, total }) => <tr key={symbol}><td>{symbol}</td><td>{total}</td><td>{total}</td></tr>)}
    </tbody></table>
  </section>
}

export default function Reactions() {
  const page = pages[4]
  const [library, setLibrary] = useState(null)
  const [libraryError, setLibraryError] = useState('')
  const [equation, setEquation] = useState('')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    api('/reactions', { signal: controller.signal }).then(setLibrary).catch((failure) => {
      if (!controller.signal.aborted) setLibraryError(failure.message)
    })
    return () => controller.abort()
  }, [])

  async function balance(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setResult(null)
    try { setResult(await send('/reactions/balance', { equation })) }
    catch (failure) { setError(failure.message) }
    finally { setBusy(false) }
  }

  function choose(value) {
    setEquation(value)
    setResult(null)
    setError('')
  }

  return <>
    <PageHeading {...page} title={page.label} />
    <div className="tool-layout">
      <nav className="panel tool-nav" aria-label="Reaction library"><h2>Reaction library</h2>
        {library?.map((entry) => <button type="button" key={entry.id} disabled={busy} onClick={() => choose(entry.equation)} aria-current={equation === entry.equation ? 'true' : undefined}><BookOpen size={15} />{entry.name}</button>)}
        {!library && !libraryError && <Pending>Loading reactions…</Pending>}
        <Feedback error={libraryError} />
      </nav>
      <div className="tool-main">
        <section className="panel"><h2>Balance an equation</h2><p className="muted">Choose an example or enter the reactants and products yourself.</p>
          <form onSubmit={balance}>
            <label className="field"><span>Chemical equation</span><input required maxLength={400} placeholder="e.g. H2 + O2 → H2O" value={equation} disabled={busy} onChange={(event) => choose(event.target.value)} /></label>
            <p className="muted text-xs mt-2">Use + between formulas and → or -&gt; between sides. The balancer supports neutral formulas.</p>
            <button className="button primary" disabled={busy}><Scale size={16} />{busy ? 'Balancing…' : 'Balance equation'}</button>
          </form>
          <Feedback error={error} />
        </section>
        {result ? <ReactionResult result={result} /> : <section className="panel"><h2>Balanced equation</h2><p className="empty-state">Balance an equation to see coefficients, reaction details, and atom counts.</p></section>}
      </div>
    </div>
  </>
}
