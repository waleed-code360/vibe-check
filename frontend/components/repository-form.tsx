"use client";

import { FormEvent, useState } from "react";
import { BackendStatus } from "@/components/backend-status";

type AnalysisResult = {
  repository: { name: string; owner: string };
  summary: {
    files: number;
    directories: number;
    primary_language: string | null;
    dependency_count: number;
  };
  languages: Record<string, number>;
  frameworks: string[];
  package_managers: string[];
  manifest_files: string[];
};

type ApiError = {
  detail?: string | Array<{ msg?: string }>;
};

function GitHubIcon() {
  return (
    <svg
      aria-hidden="true"
      className="h-5 w-5 shrink-0"
      fill="currentColor"
      viewBox="0 0 24 24"
    >
      <path d="M12 .7a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2.24c-3.22.7-3.9-1.37-3.9-1.37-.52-1.34-1.28-1.7-1.28-1.7-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.57-.29-5.27-1.28-5.27-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .96-.31 3.16 1.18a10.96 10.96 0 0 1 5.75 0c2.2-1.49 3.16-1.18 3.16-1.18.62 1.58.23 2.75.11 3.04.73.8 1.18 1.83 1.18 3.08 0 4.41-2.71 5.38-5.29 5.67.42.36.79 1.07.79 2.16v3.24c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .7Z" />
    </svg>
  );
}

function ArrowIcon() {
  return (
    <svg
      aria-hidden="true"
      className="h-4 w-4"
      fill="none"
      viewBox="0 0 20 20"
    >
      <path
        d="M4 10h12m-5-5 5 5-5 5"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.8"
      />
    </svg>
  );
}

export function RepositoryForm() {
  const [repositoryUrl, setRepositoryUrl] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const url = repositoryUrl.trim();
    if (!url) {
      setError("Enter a public GitHub repository URL.");
      setResult(null);
      return;
    }

    setError("");
    setResult(null);
    setIsLoading(true);

    const apiBaseUrl =
      process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

    try {
      const response = await fetch(`${apiBaseUrl}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repository_url: url }),
      });
      const body: AnalysisResult | ApiError = await response.json();

      if (!response.ok) {
        const detail = "detail" in body ? body.detail : undefined;
        const message =
          typeof detail === "string"
            ? detail
            : Array.isArray(detail) && detail[0]?.msg
              ? detail[0].msg.replace(/^Value error, /, "")
              : "Repository analysis failed. Please try again.";
        throw new Error(message);
      }

      setResult(body as AnalysisResult);
    } catch (requestError) {
      setError(
        requestError instanceof Error &&
          requestError.message !== "Failed to fetch"
          ? requestError.message
          : "Could not reach the analysis service. Make sure the backend is running.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="mt-10 w-full max-w-3xl">
      <form
        className="flex flex-col gap-3 rounded-2xl border border-white/10 bg-white/[0.045] p-2.5 shadow-2xl shadow-black/30 backdrop-blur sm:flex-row"
        onSubmit={handleSubmit}
      >
        <label className="sr-only" htmlFor="repository-url">
          Public GitHub repository URL
        </label>
        <div className="flex min-w-0 flex-1 items-center gap-3 px-3 text-zinc-500">
          <GitHubIcon />
          <input
            autoComplete="url"
            className="min-w-0 flex-1 bg-transparent py-3 text-sm text-white outline-none placeholder:text-zinc-600 sm:text-base"
            id="repository-url"
            name="repository-url"
            onChange={(event) => setRepositoryUrl(event.target.value)}
            placeholder="https://github.com/owner/repository"
            type="url"
            value={repositoryUrl}
          />
        </div>
        <button
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-300 px-5 py-3.5 text-sm font-semibold text-emerald-950 transition hover:bg-emerald-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300 disabled:cursor-not-allowed disabled:bg-emerald-300/60"
          disabled={isLoading}
          type="submit"
        >
          {isLoading ? (
            <>
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-emerald-950/30 border-t-emerald-950" />
              Analyzing…
            </>
          ) : (
            <>
              Analyze Repository
              <ArrowIcon />
            </>
          )}
        </button>
      </form>

      <div aria-live="polite" className="min-h-6">
        {error ? (
          <p className="mt-3 text-sm text-rose-300">{error}</p>
        ) : null}
      </div>

      <BackendStatus />

      {result ? <ProjectOverview result={result} /> : null}
    </div>
  );
}

function ProjectOverview({ result }: { result: AnalysisResult }) {
  const totalLanguageFiles = Object.values(result.languages).reduce(
    (sum, count) => sum + count,
    0,
  );
  const statistics = [
    ["Primary language", result.summary.primary_language ?? "Not detected"],
    ["Files", result.summary.files.toLocaleString()],
    ["Directories", result.summary.directories.toLocaleString()],
    ["Dependencies", result.summary.dependency_count.toLocaleString()],
  ];

  return (
    <section className="mt-10 rounded-2xl border border-white/10 bg-[#0a0e14]/95 p-5 text-left shadow-2xl shadow-black/20 sm:p-7">
      <div className="flex flex-col gap-2 border-b border-white/[0.08] pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.16em] text-emerald-300">
            Project Overview
          </p>
          <h2 className="mt-2 break-all text-xl font-semibold text-white">
            {result.repository.owner}/{result.repository.name}
          </h2>
        </div>
        <p className="text-xs text-zinc-500">
          Public repository · basic analysis
        </p>
      </div>

      <dl className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {statistics.map(([label, value]) => (
          <div
            className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-4"
            key={label}
          >
            <dt className="text-xs text-zinc-500">{label}</dt>
            <dd className="mt-2 break-words text-base font-medium text-zinc-100">
              {value}
            </dd>
          </div>
        ))}
      </dl>

      <div className="mt-7 grid gap-7 sm:grid-cols-2">
        <OverviewList
          emptyLabel="No framework detected"
          items={result.frameworks}
          title="Frameworks"
        />
        <OverviewList
          emptyLabel="No package manager detected"
          items={result.package_managers}
          title="Package managers"
        />
      </div>

      <div className="mt-7">
        <h3 className="text-sm font-medium text-zinc-200">Language breakdown</h3>
        {Object.entries(result.languages).length ? (
          <div className="mt-4 space-y-3">
            {Object.entries(result.languages).map(([language, count]) => {
              const percentage =
                totalLanguageFiles === 0
                  ? 0
                  : Math.round((count / totalLanguageFiles) * 100);
              return (
                <div key={language}>
                  <div className="mb-1.5 flex justify-between text-xs">
                    <span className="text-zinc-300">{language}</span>
                    <span className="font-mono text-zinc-500">
                      {count} files · {percentage}%
                    </span>
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-emerald-300 to-cyan-300"
                      style={{ width: `${Math.max(percentage, 1)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="mt-3 text-sm text-zinc-500">
            No supported source file extensions were detected.
          </p>
        )}
      </div>
    </section>
  );
}

function OverviewList({
  emptyLabel,
  items,
  title,
}: {
  emptyLabel: string;
  items: string[];
  title: string;
}) {
  return (
    <div>
      <h3 className="text-sm font-medium text-zinc-200">{title}</h3>
      {items.length ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {items.map((item) => (
            <span
              className="rounded-full border border-white/10 bg-white/[0.035] px-3 py-1.5 text-xs text-zinc-300"
              key={item}
            >
              {item}
            </span>
          ))}
        </div>
      ) : (
        <p className="mt-3 text-sm text-zinc-500">{emptyLabel}</p>
      )}
    </div>
  );
}
