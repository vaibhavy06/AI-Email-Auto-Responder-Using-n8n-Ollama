import { useQuery } from '@tanstack/react-query'
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { PageHeader } from '../components/bits'

const COLORS = ['#5b73fc', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899', '#64748b']

export default function Analytics() {
  const { data: overview } = useQuery({ queryKey: ['overview'], queryFn: api.overview })
  const { data: cats } = useQuery({ queryKey: ['categories'], queryFn: api.categories })
  const { data: act } = useQuery({ queryKey: ['activity-30'], queryFn: () => api.activity(30) })

  const catData = cats?.categories ?? []
  const acceptance = overview && overview.drafts > 0
    ? Math.round(((overview.sent + overview.approved) / overview.drafts) * 100)
    : null

  return (
    <div>
      <PageHeader title="Analytics" subtitle="Processing volume, categories, and outcomes." />
      <div className="grid md:grid-cols-2 gap-4">
        <div className="card p-5">
          <h2 className="text-sm font-semibold mb-4">Volume (30 days)</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={act?.activity ?? []}>
                <CartesianGrid stroke="#2b3542" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} allowDecimals={false} />
                <Tooltip contentStyle={{ background: '#1b2230', border: '1px solid #2b3542', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="count" fill="#5b73fc" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card p-5">
          <h2 className="text-sm font-semibold mb-4">Category distribution</h2>
          <div className="h-56">
            {catData.length === 0 ? (
              <p className="text-sm text-ink-500">No data yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={catData} dataKey="count" nameKey="name" innerRadius={50} outerRadius={80} paddingAngle={2}>
                    {catData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#1b2230', border: '1px solid #2b3542', borderRadius: 8, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
          <div className="flex flex-wrap gap-2 mt-2">
            {catData.map((c, i) => (
              <span key={c.name} className="text-xs text-ink-400">
                <span className="inline-block w-2 h-2 rounded-full mr-1" style={{ background: COLORS[i % COLORS.length] }} />
                {c.name} ({c.count})
              </span>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
        {[
          ['Total processed', overview?.total_emails],
          ['Draft acceptance', acceptance != null ? `${acceptance}%` : '—'],
          ['Rejected drafts', overview?.rejected],
          ['Failures', overview?.failed],
        ].map(([label, v]) => (
          <div key={label as string} className="card p-4">
            <div className="text-xs text-ink-400 uppercase tracking-wide">{label}</div>
            <div className="mt-1 text-xl font-semibold">{v ?? '—'}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
