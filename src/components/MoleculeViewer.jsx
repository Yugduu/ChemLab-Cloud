import { useEffect, useRef, useState } from 'react'
import { Minus, Plus, RotateCcw } from 'lucide-react'

// Reuse one WebGL context and its listeners when returning to the explorer.
let sharedViewer

export function MoleculeViewer({ structure, theme, name }) {
  const container = useRef(null)
  const viewer = useRef(null)
  const fittedView = useRef(null)
  const [status, setStatus] = useState('loading')

  useEffect(() => {
    let active = true
    const element = container.current
    import('3dmol/build/3Dmol.es6-min.js').then(({ createViewer }) => {
      if (!active) return
      if (!sharedViewer) {
        const host = document.createElement('div')
        host.className = 'viewer-host'
        element.append(host)
        const model = createViewer(host)
        if (!model) throw new Error('WebGL is unavailable')
        sharedViewer = { host, model, defaultView: model.getView() }
      } else {
        element.append(sharedViewer.host)
      }
      viewer.current = sharedViewer.model
      viewer.current.resize()
      setStatus('ready')
    }).catch(() => { if (active) setStatus('unavailable') })
    return () => {
      active = false
      viewer.current?.clear()
      viewer.current = null
      element.replaceChildren()
    }
  }, [])

  useEffect(() => {
    const model = viewer.current
    if (status !== 'ready' || !model) return
    model.removeAllModels()
    model.addModel(structure, 'sdf', { keepH: true })
    model.setStyle({ stick: { radius: 0.1, colorscheme: 'Jmol' }, sphere: { scale: 0.24, colorscheme: 'Jmol' } })
    model.setView(sharedViewer.defaultView)
    model.zoomTo()
    fittedView.current = model.getView()
    model.render()
  }, [structure, status])

  useEffect(() => {
    if (status === 'ready') {
      viewer.current.setBackgroundColor(theme === 'dark' ? '#1a2940' : '#f7f9fd')
      viewer.current.render()
    }
  }, [theme, status])

  function changeView(action) {
    const model = viewer.current
    if (action === 'reset') model.setView(fittedView.current)
    else model.zoom(action === 'in' ? 1.16 : 1 / 1.16)
    model.render()
  }

  function handleKey(event) {
    const turns = { ArrowLeft: [-15, 'y'], ArrowRight: [15, 'y'], ArrowUp: [-15, 'x'], ArrowDown: [15, 'x'] }
    if (viewer.current && Object.hasOwn(turns, event.key)) {
      event.preventDefault()
      viewer.current.rotate(...turns[event.key])
    }
  }

  return <div className="viewer-stage">
    <div className="viewer-canvas" ref={container} role="region" aria-label={`Interactive 3D structure of ${name}`} tabIndex={status === 'ready' ? 0 : undefined} onKeyDown={handleKey} />
    {status === 'ready' ? <div className="viewer-controls">
      <button className="icon-button" aria-label="Zoom in" title="Zoom in" onClick={() => changeView('in')}><Plus size={17} /></button>
      <button className="icon-button" aria-label="Zoom out" title="Zoom out" onClick={() => changeView('out')}><Minus size={17} /></button>
      <button className="icon-button" aria-label="Reset view" title="Reset view" onClick={() => changeView('reset')}><RotateCcw size={16} /></button>
    </div> : <p className="viewer-message" role="status">{status === 'loading' ? 'Loading the 3D viewer…' : '3D needs a browser with WebGL. The 2D structure is available.'}</p>}
  </div>
}
