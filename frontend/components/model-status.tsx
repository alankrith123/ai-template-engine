"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

const PROVIDER_LABEL: Record<string, string> = { ollama: "Ollama", gemini: "Gemini", fake: "Demo" };

/** Shows which model writes the content and whether it's reachable. */
export function ModelStatus({ className }: { className?: string }) {
  const { data, isLoading, isError } = useQuery({ queryKey: ["llm-status"], queryFn: api.llmStatus, refetchInterval: 30_000 });
  const ready = data?.ready && !isError;
  const label = isError ? "Backend offline" : isLoading ? "Checking model…" : `${PROVIDER_LABEL[data!.provider] ?? data!.provider} · ${data!.model}`;
  const title = isError ? "Can't reach the backend at /api" : data?.detail;
  return (
    <div
      title={title}
      className={cn("hidden items-center gap-2 rounded-full border border-border bg-surface px-2.5 py-1 text-xs text-muted-foreground sm:flex", className)}
    >
      <span className="relative flex h-2 w-2">
        {ready && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-success opacity-50" />}
        <span className={cn("relative inline-flex h-2 w-2 rounded-full", isLoading ? "bg-muted-foreground" : ready ? "bg-success" : "bg-danger")} />
      </span>
      <span className="max-w-52 truncate">{label}</span>
    </div>
  );
}
