import { useQuery } from '@tanstack/react-query'
import { api } from '../services/api'
import { PageHeader, StatCard } from '../components/bits'
import { CheckCircle2, XCircle, Cpu, Database, Server } from 'lucide-react'

export default function SystemHealth() {
  const { data, isLoading, refetch, isFetching } = useQuery({
    queryKey: ['system'],
    queryFn: api.systemStatus,
    refetchInterval: 15_000,
  })
  const { data: auth } = useQuery({ queryKey: ['auth'], queryFn: api.authStatus })

  if (isLoading || !data) return <div className="text-ink-400">Loading…</div>

  const Row = ({ ok, label, detail }: { ok: boolean; label: string; detail?: string }) => (
    <div className="flex items-center gap-3 py-2.5 border-b border-ink-800 last:border-0">
      {ok ? <CheckCircle2 className="w-5 h-5 text-emerald-400" /> : <XCircle className="w-5 h-5 text-red-400" />}
      <div>
        <div className="text-sm font-medium">{label}</div>
        {detail && <div className="text-xs text-ink-500">{detail}</div>}
      </div>
    </div>
  )

  return (
    <div className="max-w-3xl">
      <PageHeader
        title="System Health"
        subtitle="Backend, database, Ollama, and integrations."
        actions={<button className="btn-ghost" onClick={() => refetch()} disabled={isFetching}>Refresh</button>}
      />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <StatCard label="Backend" value={data.backend} icon={<Server className="w-4 h-4 text-ink-500" />} />
        <StatCard label="Database" value={data.database} icon={<Database className="w-4 h-4 text-ink-500" />} />
        <StatCard label="Ollama" value={data.ollama.available ? 'Online' : 'Offline'} icon={<Cpu className="w-4 h-4 text-ink-500" />} />
        <StatCard label="Gmail" value={auth?.connected ? 'Connected' : 'Not connected'} />
      </div>

      <div className="card p-5 mb-4">
        <h2 className="text-sm font-semibold mb-2">Services</h2>
        <Row ok={data.backend === 'ok'} label="FastAPI backend" detail={`v${data.version} · mode: ${data.approval_mode}`} />
        <Row ok={data.database === 'ok'} label="Database" detail="SQLite / PostgreSQL-compatible" />
        <Row
          ok={data.ollama.available}
          label={`Ollama (${data.ollama.base_url})`}
          detail={
            data.ollama.available
              ? `Model: ${data.ollama.model} · installed: ${data.ollama.models_installed.join(', ') || 'none'}`
              : data.ollama.error ?? 'Unreachable — start Ollama and pull the model'
          }
        />
        <Row ok={auth?.connected ?? false} label="Gmail OAuth" detail={auth?.email ?? 'Not connected'} />
      </div>

      <div className="card p-5">
        <h2 className="text-sm font-semibold mb-2">Safety controls</h2>
        <Row ok={!data.kill_switch} label="Kill switch" detail={data.kill_switch ? 'ACTIVE — all automation halted' : 'Inactive'} />
        <Row ok={data.failed_workflows === 0} label="Failed workflows" detail={String(data.failed_workflows)} />
        {!data.ollama.available && (
          <div className="mt-3 text-xs text-amber-400 bg-amber-500/10 rounded-lg p-3">
            Ollama is required for classification and draft generation. Install from ollama.com,
            then run: <code className="font-mono">ollama pull {data.ollama.model}</code>
          </div>
        )}
      </div>
    </div>
  )
}
