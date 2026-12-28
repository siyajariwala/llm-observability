"use client";

export default function Error({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="mx-auto max-w-3xl p-8">
      <h1 className="mb-4 text-2xl font-bold">LLM Observability</h1>
      <div className="rounded border border-red-400/40 p-6">
        <p className="mb-2 font-semibold text-red-400">Couldn&apos;t load traces</p>
        <p className="mb-4 text-sm text-gray-400">
          The trace server isn&apos;t reachable, or the API key is wrong. Check that the
          server is running and that TRACES_URL and TRACES_API_KEY are set correctly.
        </p>
        <button
          onClick={() => reset()}
          className="rounded border border-gray-300/40 px-3 py-1 text-sm hover:bg-gray-300/10"
        >
          Try again
        </button>
      </div>
    </main>
  );
}