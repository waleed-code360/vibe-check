import { RepositoryForm } from "@/components/repository-form";

const steps = [
  {
    number: "01",
    title: "Paste a public repository",
    description: "Start with a GitHub URL. No account connection is needed.",
  },
  {
    number: "02",
    title: "Let VibeCheck inspect it",
    description: "We safely inspect its files, languages, and project manifests.",
  },
  {
    number: "03",
    title: "Understand what was built",
    description: "Get a clear explanation designed for humans, not just tools.",
  },
];

function MarkIcon() {
  return (
    <svg
      aria-hidden="true"
      className="h-8 w-8"
      fill="none"
      viewBox="0 0 32 32"
    >
      <rect height="30" rx="9" stroke="currentColor" width="30" x="1" y="1" />
      <path
        d="m9 10 7 13 7-13M12 10h8"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="2"
      />
    </svg>
  );
}

export default function Home() {
  return (
    <main className="relative isolate min-h-screen overflow-hidden">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 -z-10 opacity-[0.14]"
        style={{
          backgroundImage:
            "linear-gradient(rgba(255,255,255,.07) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.07) 1px, transparent 1px)",
          backgroundSize: "52px 52px",
          maskImage:
            "linear-gradient(to bottom, black 0%, transparent 72%)",
        }}
      />

      <nav className="mx-auto flex w-full max-w-7xl items-center justify-between px-5 py-6 sm:px-8 lg:px-10">
        <a
          aria-label="VibeCheck home"
          className="flex items-center gap-3 text-lg font-semibold tracking-tight text-white"
          href="#"
        >
          <span className="text-emerald-300">
            <MarkIcon />
          </span>
          VibeCheck
        </a>
        <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 font-mono text-[11px] uppercase tracking-[0.18em] text-zinc-400">
          Phase 02
        </span>
      </nav>

      <section className="mx-auto flex w-full max-w-5xl flex-col items-center px-5 pb-24 pt-20 text-center sm:px-8 sm:pt-28 lg:pt-32">
        <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-emerald-300/20 bg-emerald-300/[0.06] px-3.5 py-2 font-mono text-xs text-emerald-200">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-300 shadow-[0_0_12px_rgba(110,231,183,0.9)]" />
          A clearer view of AI-assisted code
        </div>

        <h1 className="max-w-4xl text-balance text-5xl font-semibold leading-[0.98] tracking-[-0.055em] text-white sm:text-7xl lg:text-[5.5rem]">
          Understand the code{" "}
          <span className="bg-gradient-to-r from-emerald-200 via-emerald-300 to-cyan-300 bg-clip-text text-transparent">
            AI built for you.
          </span>
        </h1>

        <p className="mt-7 max-w-2xl text-pretty text-base leading-7 text-zinc-400 sm:text-lg sm:leading-8">
          Paste a public GitHub repository and VibeCheck will reveal its
          languages, frameworks, dependencies, and project structure.
        </p>

        <RepositoryForm />

        <div className="mt-24 grid w-full gap-px overflow-hidden rounded-2xl border border-white/10 bg-white/10 text-left sm:grid-cols-3">
          {steps.map((step) => (
            <article
              className="bg-[#0a0e14]/95 p-6 sm:min-h-48 sm:p-7"
              key={step.number}
            >
              <span className="font-mono text-xs text-emerald-300">
                {step.number}
              </span>
              <h2 className="mt-8 text-base font-medium text-white">
                {step.title}
              </h2>
              <p className="mt-2 text-sm leading-6 text-zinc-500">
                {step.description}
              </p>
            </article>
          ))}
        </div>
      </section>

      <footer className="mx-auto flex w-full max-w-7xl flex-col gap-3 border-t border-white/[0.07] px-5 py-7 text-xs text-zinc-600 sm:flex-row sm:items-center sm:justify-between sm:px-8 lg:px-10">
        <p>VibeCheck · Phase 2 repository analysis</p>
        <p>Public repositories only. No repository code is executed.</p>
      </footer>
    </main>
  );
}
