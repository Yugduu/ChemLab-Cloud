import { CartesianGrid, Line, LineChart, ReferenceDot, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

function tick(value) {
  return Number(value.toPrecision(4)).toString()
}

export function ExperimentResult({ result, actions }) {
  const { chart } = result
  return <section className="panel experiment-result">
    <div className="panel-head"><h2>Experiment results</h2>{actions}</div>
    <dl className="molecule-stats experiment-stats">{result.metrics.map(({ label, value, unit }) => <div key={label}><dt>{label}</dt><dd>{value} {unit && <small>{unit}</small>}</dd></div>)}</dl>
    <div className="chart-frame">
      <p className="chart-title">{chart.y_label}</p>
      <div className="chart" aria-label={`${chart.y_label} versus ${chart.x_label}`}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chart.points} margin={{ top: 9, right: 17, bottom: 4, left: 0 }}>
            <CartesianGrid stroke="var(--line)" strokeDasharray="4 4" />
            <XAxis type="number" dataKey="x" domain={chart.x_range} tickFormatter={tick} tickCount={5} height={26}
              tick={{ fill: 'var(--muted)', fontSize: 11 }} axisLine={{ stroke: 'var(--line)' }} tickLine={false} />
            <YAxis type="number" domain={chart.domain ?? [0, 'auto']} tickFormatter={tick} width={60} tickCount={5}
              tick={{ fill: 'var(--muted)', fontSize: 11 }} axisLine={{ stroke: 'var(--line)' }} tickLine={false} />
            <Tooltip labelFormatter={(x) => `${chart.x_label} = ${tick(Number(x))}`} formatter={(y) => [tick(y), chart.y_label]}
              contentStyle={{ background: 'var(--surface)', borderColor: 'var(--line)', color: 'var(--text)', borderRadius: 8 }}
              itemStyle={{ color: 'var(--text)' }} labelStyle={{ color: 'var(--muted)' }} />
            <Line type="linear" dataKey="y" stroke="var(--accent)" strokeWidth={2.5} dot={false} isAnimationActive={false} />
            <ReferenceDot x={chart.selected.x} y={chart.selected.y} r={5} fill="var(--accent)" stroke="var(--surface)" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="chart-x-label">{chart.x_label}</p>
    </div>
    <p className="muted">{result.interpretation}</p>
  </section>
}
