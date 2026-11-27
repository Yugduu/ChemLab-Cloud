import { useEffect, useState } from 'react'
import { ArrowRight, ArrowUpRight, Atom, BookOpen, Clock3, FlaskConical, Lightbulb, Play } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Formula, SectionLink } from '../components/ui'
import { api, formatDate } from '../lib/api'
import { pages } from '../lib/navigation'

const suggestedMolecules = [
  { key: 'water', title: 'Water', detail: 'H2O' },
  { key: 'caffeine', title: 'Caffeine', detail: 'C8H10N4O2' },
  { key: 'glucose', title: 'Glucose', detail: 'C6H12O6' },
]

const suggestedExperiments = [
  { key: 'ph', title: 'Acid–base pH', detail: 'pH and neutralization' },
  { key: 'dilution', title: 'Dilution and concentration', detail: 'Conservation of solute' },
  { key: 'rate', title: 'Reaction rate', detail: 'First-order kinetics' },
]

function ActivityList({ type, entries, suggested }) {
  const isMolecule = type === 'molecules'
  const RowIcon = isMolecule ? Atom : FlaskConical
  const base = isMolecule ? '/molecules?m=' : '/lab?experiment='
  const rows = entries.length ? entries : suggested
  return <div className="activity-list">{rows.map((entry, index) => <Link className="activity-row" to={`${base}${encodeURIComponent(entry.key)}`} key={entry.key}>
    <span className={`row-icon ${isMolecule ? ['blue', 'violet', 'cyan'][index % 3] : 'blue'}`}><RowIcon size={18} strokeWidth={1.7} /></span>
    <span className="row-info"><strong>{entry.title}</strong><small>{isMolecule ? <Formula value={entry.detail} /> : entry.detail}</small></span>
    {entry.updated_at && <small className="row-date">{formatDate(entry.updated_at)}</small>}
    <ArrowUpRight className="row-arrow" size={16} />
  </Link>)}</div>
}

export function Dashboard() {
  const [activity, setActivity] = useState({ molecules: [], experiments: [] })
  useEffect(() => {
    const controller = new AbortController()
    api('/activity', { signal: controller.signal }).then(setActivity).catch(() => {})
    return () => controller.abort()
  }, [])

  return <div className="dashboard">
    <header className="dashboard-heading"><h1>Dashboard</h1><p>Welcome to your chemistry workspace.</p></header>
    <section className="hero" aria-labelledby="hero-title">
      <div className="hero-grid" />
      <div className="hero-content">
        <p className="hero-kicker"><Atom size={16} /> COMPUTATIONAL CHEMISTRY</p>
        <h2 id="hero-title">Chemistry starts<br />with curiosity.</h2>
        <p className="hero-copy">Run virtual experiments, explore molecular structures, and bring chemistry to life in your browser.</p>
        <div className="hero-actions">
          <Link className="button primary" to="/lab"><Play size={15} fill="currentColor" />Launch Virtual Lab</Link>
          <Link className="button hero-secondary" to="/molecules">Explore molecules<ArrowRight size={16} /></Link>
        </div>
      </div>
    </section>

    <section className="quick-access" aria-labelledby="quick-title">
      <div className="section-heading"><h2 id="quick-title">Quick access</h2><Link className="text-link" to="/research"><BookOpen size={15} />Open workspace<ArrowRight size={15} /></Link></div>
      <div className="quick-grid">{pages.slice(1, 5).map(({ to, icon: Icon, label, description, tone }) => <Link className="quick-card" to={to} key={to}>
        <div className="flex items-start justify-between"><span className={`feature-icon ${tone}`}><Icon size={23} strokeWidth={1.8} /></span><ArrowUpRight className="card-arrow" size={18} /></div>
        <h3>{label}</h3><p>{description}</p>
      </Link>)}</div>
    </section>

    <div className="activity-grid">
      <section className="panel activity-panel" aria-labelledby="molecules-heading">
        <div className="panel-head"><h2 id="molecules-heading"><Clock3 size={17} />Recent molecules</h2><SectionLink to="/molecules">Browse</SectionLink></div>
        {!activity.molecules.length && <p className="activity-caption">Suggested molecules</p>}
        <ActivityList type="molecules" entries={activity.molecules} suggested={suggestedMolecules} />
      </section>
      <section className="panel activity-panel" aria-labelledby="experiments-heading">
        <div className="panel-head"><h2 id="experiments-heading"><Clock3 size={17} />Recent experiments</h2><SectionLink to="/lab">Open lab</SectionLink></div>
        {!activity.experiments.length && <p className="activity-caption">Suggested simulations</p>}
        <ActivityList type="experiments" entries={activity.experiments} suggested={suggestedExperiments} />
      </section>
    </div>

    <aside className="science-note"><span className="feature-icon amber"><Lightbulb size={22} /></span><div><h2>Lab note</h2><p>A drop of one pH unit corresponds to a tenfold increase in hydrogen ion activity.</p></div></aside>
  </div>
}
