import { useState } from 'react'
import { Clock3, Droplets, FlaskConical, Play } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { SaveRecord } from '../components/EntryForm'
import { ExperimentResult } from '../components/ExperimentResult'
import { Feedback, Fields, PageHeading } from '../components/ui'
import { send } from '../lib/api'
import { pages } from '../lib/navigation'

const variable = (key, label, unit, initial, min, max) => ({ key, label, unit, initial, min, max })
const experiments = {
  ph: {
    title: 'Acid–base pH', icon: FlaskConical,
    description: 'Model a titration between a strong acid and a strong base.',
    instructions: 'Enter the starting acid and base concentrations, the starting acid volume, and the volume of base added. Run the simulation, then compare the selected pH with the equivalence point on the curve.',
    assumptions: 'The acid and base dissociate completely and react 1:1. The model assumes an ideal solution at 25 °C, additive volumes, and Kw = 1 × 10⁻¹⁴.',
    fields: [variable('acid', 'Acid concentration', 'mol/L', 0.1, 0.0001, 1), variable('acid_ml', 'Acid volume', 'mL', 25, 0.1, 1000),
      variable('base', 'Base concentration', 'mol/L', 0.1, 0.0001, 1), variable('base_ml', 'Added base volume', 'mL', 20, 0, 2000)],
  },
  dilution: {
    title: 'Dilution and concentration', icon: Droplets,
    description: 'See how increasing solution volume changes concentration.',
    instructions: 'Enter the initial concentration and volume. Choose a final volume at least as large as the initial volume, then compare the new concentration with the point on the curve.',
    assumptions: 'The solute stays dissolved and its amount stays constant. The model uses C₁V₁ = C₂V₂ with volumes in the same units.',
    fields: [variable('initial', 'Initial concentration', 'mol/L', 0.5, 0.0001, 10), variable('volume', 'Initial volume', 'mL', 50, 0.1, 2000),
      variable('final', 'Final volume', 'mL', 200, 0.1, 10000)],
  },
  rate: {
    title: 'Reaction rate', icon: Clock3,
    description: 'Track the concentration of a disappearing reactant over time.',
    instructions: 'Set a starting concentration, a rate constant and a duration. Run the simulation, then change the rate constant to see how the curve and half-life respond.',
    assumptions: 'A single irreversible first-order process has a constant rate constant k. The model uses [A] = [A]₀ exp(−kt), with half-life ln(2) ÷ k.',
    fields: [variable('initial', 'Initial concentration', 'mol/L', 1, 0.0001, 10), variable('constant', 'Rate constant k', 's⁻¹', 0.15, 0.000001, 10),
      variable('time', 'Elapsed time', 's', 30, 0.01, 86400)],
  },
}

function Simulation({ kind }) {
  const tool = experiments[kind]
  const [values, setValues] = useState(() => Object.fromEntries(tool.fields.map((field) => [field.key, field.initial])))
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setResult(null)
    try { setResult({ data: await send(`/simulations/${kind}`, values), inputs: values }) }
    catch (failure) { setError(failure.message) }
    finally { setBusy(false) }
  }

  return <div className="tool-main">
    <section className="panel">
      <h2>{tool.title}</h2><p className="muted">{tool.description}</p>
      <div className="experiment-instructions"><h3>Instructions</h3><p>{tool.instructions}</p></div>
      <form onSubmit={run}>
        <Fields fields={tool.fields} values={values} onChange={(key, value) => setValues({ ...values, [key]: value })} />
        <button className="button primary" disabled={busy}><Play size={16} />{busy ? 'Running…' : 'Run experiment'}</button>
      </form>
      <Feedback error={error} />
      <details className="assumptions" open><summary>Model assumptions</summary><p>{tool.assumptions}</p></details>
    </section>
    {result ? <ExperimentResult result={result.data} actions={<SaveRecord label="Save experiment" entry={{ kind: 'experiment', source: kind, title: tool.title, inputs: result.inputs }} />} /> : <section className="panel"><h2>Experiment results</h2><p className="empty-state">Run the simulation to see its measurements and graph.</p></section>}
  </div>
}

export default function Lab() {
  const page = pages[1]
  const [params] = useSearchParams()
  const requested = params.get('experiment')
  const kind = Object.hasOwn(experiments, requested) ? requested : 'ph'
  return <>
    <PageHeading {...page} title={page.label} description="Explore chemistry through educational mathematical simulations." />
    <div className="tool-layout">
      <nav className="panel tool-nav" aria-label="Experiments"><h2>Available simulations</h2>
        {Object.entries(experiments).map(([key, { title, icon: Icon }]) => <Link key={key} to={`?experiment=${key}`} aria-current={kind === key ? 'true' : undefined}><Icon size={16} />{title}</Link>)}
      </nav>
      <Simulation key={kind} kind={kind} />
    </div>
  </>
}
