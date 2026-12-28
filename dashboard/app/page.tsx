import { Suspense } from "react";
import Link from "next/link";
type Trace = {
  id: number;
  created_at: string;
  prompt: string;
  response: string;
  model: string;
  latency_s: number;
  tokens_in: number;
  tokens_out: number;
  cost_usd: number | null;
  check_verdict: string | null;
};

async function getTraces(): Promise<Trace[]> {
  const res = await fetch(process.env.TRACES_URL as string, {
    headers: { "x-api-key": process.env.TRACES_API_KEY ?? "" },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Server returned ${res.status}`);
  return res.json();
}

function VerdictBadge({ verdict }: { verdict: string | null }) {
  const styles: Record<string, string> = {
    supported: "bg-green-100 text-green-800",
    unsupported: "bg-red-100 text-red-800",
    unclear: "bg-yellow-100 text-yellow-800",
  };
  const label = verdict ?? "not checked";
  const style = styles[verdict ?? ""] ?? "bg-gray-100 text-gray-700";
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${style}`}>
      {label}
    </span>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-gray-300/40 p-4">
      <p className="text-xs uppercase text-gray-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value}</p>
    </div>
  );
}

async function Dashboard() {
  const traces = await getTraces();

  const totalCost = traces.reduce((sum, t) => sum + (t.cost_usd ?? 0), 0);
  const avgLatency =
    traces.length === 0
      ? 0
      : traces.reduce((sum, t) => sum + t.latency_s, 0) / traces.length;
  const checked = traces.filter(
    (t) => t.check_verdict === "supported" || t.check_verdict === "unsupported"
  );
  const flagged = checked.filter((t) => t.check_verdict === "unsupported");
  const flaggedPct =
    checked.length === 0 ? "—" : `${Math.round((flagged.length / checked.length) * 100)}%`;

  return (
    <>
      <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard label="Traces" value={String(traces.length)} />
        <StatCard label="Total cost" value={`$${totalCost.toFixed(5)}`} />
        <StatCard label="Avg latency" value={`${avgLatency.toFixed(2)}s`} />
        <StatCard label="Flagged" value={flaggedPct} />
      </div>

      <div className="overflow-x-auto rounded border border-gray-300/40">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-gray-300/40 text-xs uppercase text-gray-500">
            <tr>
              <th className="p-3">Time</th>
              <th className="p-3">Question</th>
              <th className="p-3">Model</th>
              <th className="p-3 text-right">Tokens in/out</th>
              <th className="p-3 text-right">Latency</th>
              <th className="p-3 text-right">Cost</th>
              <th className="p-3">Check</th>
            </tr>
          </thead>
          <tbody>
            {traces.map((t) => (
              <tr key={t.id} className="border-b border-gray-300/20">
                <td className="whitespace-nowrap p-3">
                  {new Date(t.created_at).toLocaleString("en-US", { timeZone: "UTC" })} UTC · {t.model}
                </td>
               <td className="max-w-xs truncate p-3" title={t.prompt}>
               <Link href={`/traces/${t.id}`} className="hover:underline">
              {t.prompt}
            </Link>
            </td>
                <td className="p-3">{t.model}</td>
                <td className="p-3 text-right">
                  {t.tokens_in} / {t.tokens_out}
                </td>
                <td className="p-3 text-right">{t.latency_s.toFixed(2)}s</td>
                <td className="p-3 text-right">
                  {t.cost_usd === null ? "—" : `$${t.cost_usd.toFixed(5)}`}
                </td>
                <td className="p-3">
                  <VerdictBadge verdict={t.check_verdict} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

export default function Home() {
  return (
    <main className="mx-auto max-w-6xl p-8">
      <h1 className="mb-6 text-2xl font-bold">LLM Observability</h1>
      <Suspense fallback={<p className="text-gray-500">Loading traces…</p>}>
        <Dashboard />
      </Suspense>
    </main>
  );
}