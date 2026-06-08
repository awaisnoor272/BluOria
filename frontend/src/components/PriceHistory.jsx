import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts'

const COLORS = ['#C4972A', '#1C2B4A', '#2E7D50', '#B03030', '#7B3F9E', '#1570EF']

function fmt(iso) {
  return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

export default function PriceHistory({ data }) {
  if (!data || data.length === 0) {
    return <p style={{ color: 'var(--text-3)', fontSize: '.85rem', padding: '.5rem 0' }}>No price history yet.</p>
  }

  const retailers = [...new Set(data.map(d => d.retailer))]

  // Pivot: one row per date, columns = retailer names
  const map = {}
  data.forEach(d => {
    const key = fmt(d.captured_at)
    if (!map[key]) map[key] = { date: key }
    // Show effective price (sale if present, else regular)
    map[key][d.retailer] = d.sale_price ?? d.price
    map[key][`${d.retailer}_currency`] = d.currency
  })

  const chartData = Object.values(map)

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null
    return (
      <div style={{
        background: 'var(--surface)', border: '1px solid var(--border)',
        borderRadius: 'var(--radius)', padding: '.75rem', fontSize: '.78rem',
        boxShadow: 'var(--shadow)',
      }}>
        <p style={{ fontWeight: 600, marginBottom: '.35rem', color: 'var(--text-1)' }}>{label}</p>
        {payload.map(p => (
          <p key={p.name} style={{ color: p.color }}>
            {p.name}: {p.value != null ? p.value.toFixed(2) : '—'}
          </p>
        ))}
      </div>
    )
  }

  return (
    <div className="price-chart-wrap">
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={chartData} margin={{ top: 5, right: 16, bottom: 5, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="date" tick={{ fontSize: 11, fill: 'var(--text-3)' }} />
          <YAxis tick={{ fontSize: 11, fill: 'var(--text-3)' }} width={48} />
          <Tooltip content={<CustomTooltip />} />
          <Legend wrapperStyle={{ fontSize: '.78rem', paddingTop: '8px' }} />
          {retailers.map((r, i) => (
            <Line
              key={r}
              type="monotone"
              dataKey={r}
              stroke={COLORS[i % COLORS.length]}
              strokeWidth={2.5}
              dot={{ r: 4, fill: COLORS[i % COLORS.length] }}
              activeDot={{ r: 6 }}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
