import { Check, Moon, Sun } from 'lucide-react'
import { PageHeading } from '../components/ui'
import { pages } from '../lib/navigation'

const options = [{ value: 'light', title: 'Light', icon: Sun }, { value: 'dark', title: 'Dark', icon: Moon }]

export function Settings({ theme, chooseTheme }) {
  const page = pages[6]
  return <>
    <PageHeading {...page} title={page.label} />
    <section className="panel settings-panel"><h2>Appearance</h2><p className="muted">Your theme preference is saved in this browser.</p>
      <div className="theme-options" role="group" aria-label="Color theme">{options.map(({ value, title, icon: Icon }) => <button key={value} className="option-card" type="button" aria-pressed={theme === value} onClick={() => chooseTheme(value)}>
        <span className={`theme-preview ${value}`}><i /><i /><i /></span>
        <span className="flex items-center gap-2"><Icon size={17} />{title}{theme === value && <Check size={17} className="ml-auto" />}</span>
      </button>)}</div>
    </section>
  </>
}
