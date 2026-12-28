import { Suspense } from "react";
import Link from "next/link";

type Trace = {
  id: number;
  created_at: string;
  prompt: string;
  context: string | null;
  response: string;
  model: string;
  latency_s: number;
  tokens_in: number;
  tokens_out: number;
  cost_usd: number | null;
  check_verdict: string | null;
  check_reason: string | null;
};

async function getTraces(): Promise<Trace[]> {
  const res = await fetch(process.env.TRACES_URL as string, {
    headers: { "x-api-key": process.env.TRACES_API_KEY ?? "" },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Server returned ${res.status}`);
  return res.json();
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mb-6">
      <h2 className="mb-2 text-xs uppercase text-gray-500">{title}</h2>
      <div className="whitespace-pre-wrap rounded border border-gray-300/40 p-4 text-sm">
        {children}
      </div>
    </section>
  );
}

async function Detail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const traces = await getTraces();
  const t = traces.find((x) => String(x.id) === id);

  if (!t) {
    return <p className="text-gray-500">Trace {id} not found.</p>;
  }

  const verdictColor =
    t.check_verdict === "unsupported"
      ? "text-red-400"
      : t.check_verdict === "supported"
      ? "text-green-400"
      : "text-gray-400";

  return (
    <>
      <p className="mb-6 text-sm text-gray-500">
        {new Date(t.created_at).toLocaleString("en-US", { timeZone: "UTC" })} UTC · {t.model} · {t.latency_s.toFixed(2)}s ·{" "}
        {t.tokens_in}/{t.tokens_out} tokens ·{" "}
        {t.cost_usd === null ? "no cost" : `$${t.cost_usd.toFixed(5)}`}
      </p>

      <Section title="Verdict">
        <span className={`font-semibold ${verdictColor}`}>
          {t.check_verdict ?? "not checked"}
        </span>
        {t.check_reason ? <p className="mt-2">{t.check_reason}</p> : null}
      </Section>

      <Section title="Question">{t.prompt}</Section>
      <Section title="Answer">{t.response}</Section>
      <Section title="Source document">
        {t.context ?? "No source document was sent with this trace."}
      </Section>
    </>
  );
}

export default function TracePage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <main className="mx-auto max-w-3xl p-8">
      <Link href="/" className="mb-6 inline-block text-sm text-blue-400 hover:underline">
        ← Back to all traces
      </Link>
      <h1 className="mb-2 text-2xl font-bold">Trace details</h1>
      <Suspense fallback={<p className="text-gray-500">Loading…</p>}>
        <Detail params={params} />
      </Suspense>
    </main>
  );
}