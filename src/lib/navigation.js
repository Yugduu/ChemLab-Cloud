import { Activity, Atom, BookOpen, Calculator, FlaskConical, LayoutDashboard, Settings } from 'lucide-react'

export const pages = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/lab', label: 'Virtual Lab', icon: FlaskConical, tone: 'blue', description: 'Run simulations and see how changing variables affects the results.' },
  { to: '/molecules', label: 'Molecular Explorer', icon: Atom, tone: 'cyan', description: 'Look up molecules and inspect their structures in 2D and 3D.' },
  { to: '/calculator', label: 'Chemical Calculator', icon: Calculator, tone: 'violet', description: 'Solve chemistry problems with units and worked calculations.' },
  { to: '/reactions', label: 'Reaction Explorer', icon: Activity, tone: 'amber', description: 'Balance equations and learn how reactants become products.' },
  { to: '/research', label: 'Research Workspace', icon: BookOpen, tone: 'blue', description: 'Keep a notebook of molecules, results, and observations.' },
  { to: '/settings', label: 'Settings', icon: Settings, description: 'Choose how ChemLab Cloud appears on this device.' },
]
