import { useQuery } from '@tanstack/react-query'
import { api } from '../services/api'
import { PageHeader, StatusBadge, timeAgo } from '../components/bits'

export default function Sent() {
  const { data, isLoading } = useQuery({
    queryKey: ['drafts-sent'],
    queryFn: () => api.drafts({ status: 'SENT', page_size: 50 }),
  })
  return (
    <div>
      <PageHeader title="Sent Emails" subtitle="AI-assisted replies that were approved and sent." />
      <div className="card divide-y divide-ink-800">
        {isLoading && <div className="p-6 text-sm text-ink-400">Loading…</div>}
        {!isLoading && (data?.items ?? []).length === 0 && (
          <div className="p-6 text-sm text-ink-400">Nothing sent yet.</div>
        )}
        {(data?.items ?? []).map(d => (
          <div key={d.id} className="px-4 py-3.5">
            <div className="flex items-center gap-3">
              <div className="min-w-0 flex-1">
                <div className="text-sm font-medium truncate">{d.subject}</div>
                <div className="text-xs text-ink-500">To: {d.email?.sender} · {timeAgo(d.updated_at)}</div>
              </div>
              <StatusBadge status={d.status} />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
