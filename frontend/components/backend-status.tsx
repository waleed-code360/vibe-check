"use client";

import { useEffect, useState } from "react";

type ConnectionState = "checking" | "connected" | "unavailable";

const labels: Record<ConnectionState, string> = {
  checking: "Checking API",
  connected: "API connected",
  unavailable: "API unavailable",
};

export function BackendStatus() {
  const [state, setState] = useState<ConnectionState>("checking");

  useEffect(() => {
    const controller = new AbortController();
    const apiBaseUrl =
      process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

    async function checkBackend() {
      try {
        const response = await fetch(`${apiBaseUrl}/health`, {
          signal: controller.signal,
        });
        const body: unknown = await response.json();

        if (
          response.ok &&
          typeof body === "object" &&
          body !== null &&
          "status" in body &&
          body.status === "ok"
        ) {
          setState("connected");
          return;
        }

        setState("unavailable");
      } catch (error) {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setState("unavailable");
      }
    }

    void checkBackend();
    return () => controller.abort();
  }, []);

  return (
    <div
      className="mt-4 flex items-center justify-center gap-2 font-mono text-[11px] text-zinc-500"
      role="status"
    >
      <span
        className={[
          "h-1.5 w-1.5 rounded-full",
          state === "connected"
            ? "bg-emerald-300"
            : state === "unavailable"
              ? "bg-amber-300"
              : "animate-pulse bg-zinc-500",
        ].join(" ")}
      />
      {labels[state]}
    </div>
  );
}

