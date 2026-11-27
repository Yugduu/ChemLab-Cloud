import { useState } from 'react'
import { Calculator as CalculatorIcon, ChevronRight } from 'lucide-react'
import { Feedback, Fields, PageHeading } from '../components/ui'
import { send } from '../lib/api'
import { pages } from '../lib/navigation'

const formula = { key: 'formula', label: 'Chemical formula', type: 'text', maxLength: 120, placeholder: 'e.g. Ca(OH)2' }
const quantity = (key, label, unit, placeholder) => ({ key, label, unit, placeholder, min: 1e-12, max: 1e12 })
const calculators = {
  mass: { title: 'Molecular mass', description: 'Find the molar mass of a compound from its chemical formula.', fields: [formula] },
  molarity: { title: 'Molarity', description: 'Calculate moles of solute per liter of solution.', fields: [quantity('moles', 'Amount of solute', 'mol', 'e.g. 0.25'), quantity('volume', 'Solution volume', 'L', 'e.g. 0.5')] },
  dilution: { title: 'Dilution', description: 'Find the concentration after increasing the volume of a solution.', fields: [quantity('initial', 'Initial concentration', 'mol/L', 'e.g. 0.1'), quantity('volume', 'Initial volume', 'mL', 'e.g. 25'), quantity('final', 'Final volume', 'mL', 'e.g. 100')] },
  composition: { title: 'Percentage composition', description: 'Find the percentage of the total mass contributed by each element.', fields: [formula] },
  moles: { title: 'Number of moles', description: 'Convert the mass of a sample to an amount of substance.', fields: [quantity('mass', 'Sample mass', 'g', 'e.g. 18.015'), quantity('molar_mass', 'Molar mass', 'g/mol', 'e.g. 18.015')] },
}

function Calculation({ kind }) {
  const tool = calculators[kind]
  const [values, setValues] = useState(() => Object.fromEntries(tool.fields.map((field) => [field.key, ''])))
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setResult(null)
    try { setResult(await send(`/calculate/${kind}`, values)) }
    catch (failure) { setError(failure.message) }
    finally { setBusy(false) }
  }

  return <div className="tool-main">
    <section className="panel"><h2>{tool.title}</h2><p className="muted">{tool.description}</p>
      <form onSubmit={submit}>
        <Fields fields={tool.fields} values={values} onChange={(key, value) => setValues({ ...values, [key]: value })} />
        {(kind === 'mass' || kind === 'composition') && <p className="muted text-xs mt-3">Element symbols are case-sensitive. Groups like Ca(OH)₂ and hydrates like CuSO₄·5H₂O are supported.</p>}
        <button className="button primary" disabled={busy}><CalculatorIcon size={16} />{busy ? 'Calculating…' : 'Calculate'}</button>
      </form>
      <Feedback error={error} />
    </section>
    <section className="panel" aria-live="polite"><h2>Result</h2>
      {result ? <>
        <p className="muted">{result.label}</p><strong className="result-value">{result.value} {result.unit}</strong>
        {result.rows && <table className="data-table"><thead><tr><th>Element</th><th>Atoms</th><th>Mass (g/mol)</th>{kind === 'composition' && <th>Mass %</th>}</tr></thead><tbody>
          {result.rows.map((row) => <tr key={row.element}><td>{row.element}</td><td>{row.count}</td><td>{Number(row.contribution.toPrecision(7))}</td>{kind === 'composition' && <td>{row.percent.toFixed(2)}%</td>}</tr>)}
        </tbody></table>}
        <h3 className="mt-5">Calculation steps</h3><ol className="steps">{result.steps.map((step) => <li key={step}>{step}</li>)}</ol>
      </> : <p className="empty-state">Enter your values and select Calculate.</p>}
    </section>
  </div>
}

export default function Calculator() {
  const [kind, setKind] = useState('mass')
  const page = pages[3]
  return <>
    <PageHeading {...page} title={page.label} />
    <div className="tool-layout">
      <nav className="panel tool-nav" aria-label="Calculators"><h2>Calculators</h2>
        {Object.entries(calculators).map(([key, tool]) => <button type="button" key={key} onClick={() => setKind(key)} aria-current={kind === key ? 'true' : undefined}><ChevronRight size={15} />{tool.title}</button>)}
      </nav>
      <Calculation key={kind} kind={kind} />
    </div>
  </>
}
