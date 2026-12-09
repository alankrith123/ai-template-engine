"use client";

import { useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, X } from "lucide-react";
import { Input, Spinner } from "@/components/ui/primitives";
import { api } from "@/lib/api";

/** Search the project's indexed passages: handy for checking what the sources say before writing. */
export function SourceSearch({ projectId, disabled }: { projectId: string; disabled?: boolean }) {
  const [draft, setDraft] = useState("");
  const [query, setQuery] = useState("");
  const { data, isFetching, error } = useQuery({
    queryKey: ["search", projectId, query],
    queryFn: () => api.search(projectId, query),
    enabled: query.length > 1,
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setQuery(draft.trim());
  };

  return (
    <div className="border-t border-border px-3 pt-3 pb-2">
      <form onSubmit={submit} className="relative">
        <Search className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Search your sources…"
          aria-label="Search your sources"
          className="h-8 pr-8 pl-8 text-xs"
          disabled={disabled}
        />
        {query && (
          <button
            type="button"
            onClick={() => (setDraft(""), setQuery(""))}
            className="absolute top-1/2 right-2 -translate-y-1/2 cursor-pointer text-muted-foreground hover:text-foreground"
            aria-label="Clear search"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </form>
      {query.length > 1 && (
        <div className="mt-2 max-h-72 space-y-2 overflow-y-auto">
          {isFetching ? (
            <div className="flex justify-center py-3">
              <Spinner />
            </div>
          ) : error ? (
            <p className="py-2 text-xs text-danger">{(error as Error).message}</p>
          ) : data && data.length ? (
            data.map((hit) => (
              <div key={hit.chunk_id} className="rounded-lg border border-border bg-muted/40 p-2.5">
                <p className="mb-1 flex items-center justify-between gap-2 text-[11px] text-muted-foreground">
                  <span className="truncate font-medium text-foreground">
                    {hit.filename}
                    {hit.location && <span className="font-normal text-muted-foreground"> · {hit.location}</span>}
                  </span>
                  <span title="Similarity">{Math.round(hit.score * 100)}%</span>
                </p>
                <p className="line-clamp-4 text-xs leading-relaxed text-muted-foreground">{hit.text}</p>
              </div>
            ))
          ) : (
            <p className="py-2 text-center text-xs text-muted-foreground">No matching passages.</p>
          )}
        </div>
      )}
    </div>
  );
}
