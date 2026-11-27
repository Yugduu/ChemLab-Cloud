import { useEffect, useRef } from 'react'
import { AlertCircle, ArrowRight, LoaderCircle, X } from 'lucide-react'
import { Link } from 'react-router-dom'

export function Formula({ value }) {
  return value.split(/(\d+)/).map((part, index, parts) => index % 2 && !parts[index - 1].endsWith('·') ? <sub key={index}>{part}</sub> : part)
}

export function PageHeading({ icon: Icon, tone = 'blue', title, description, actions }) {
  return <header className="page-heading">
    <div className="flex items-center gap-4">
      <span className={`feature-icon ${tone}`}><Icon size={23} /></span>
      <div><h1>{title}</h1><p>{description}</p></div>
    </div>
    {actions}
  </header>
}

export function SectionLink({ to, children }) {
  return <Link className="text-link" to={to}>{children}<ArrowRight size={15} /></Link>
}

export function Feedback({ error, children }) {
  if (!error && !children) return null
  return error
    ? <p className="feedback error" role="alert"><AlertCircle size={17} />{error}</p>
    : <p className="feedback" role="status">{children}</p>
}

export function Pending({ children = 'Loading…' }) {
  return <div className="pending" role="status"><LoaderCircle className="animate-spin" size={17} />{children}</div>
}

export function Fields({ fields, values, onChange }) {
  return <div className="field-grid">{fields.map((field) => <label key={field.key} className="field">
    <span>{field.label}</span>
    <span className="input-wrap">
      <input required type={field.type ?? 'number'} step={field.type === 'text' ? undefined : 'any'}
        min={field.min} max={field.max} maxLength={field.maxLength} value={values[field.key]}
        onChange={(event) => onChange(field.key, event.target.value)} placeholder={field.placeholder} />
      {field.unit && <span className="input-unit">{field.unit}</span>}
    </span>
  </label>)}</div>
}

export function Dialog({ label, onClose, children }) {
  const dialog = useRef(null)
  useEffect(() => {
    const element = dialog.current
    element.showModal()
    return () => element.close()
  }, [])
  return <dialog ref={dialog} className="dialog" aria-label={label} onCancel={(event) => {
    event.preventDefault()
    onClose()
  }} onClick={(event) => { if (event.target === event.currentTarget) onClose() }}>
    <div className="dialog-inner">
      <div className="panel-head"><h2>{label}</h2><button type="button" className="icon-button" aria-label="Close dialog" onClick={onClose}><X size={19} /></button></div>
      {children}
    </div>
  </dialog>
}
