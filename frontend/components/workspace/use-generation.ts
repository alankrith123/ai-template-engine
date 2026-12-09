"use client";

import { useCallback, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, streamGeneration, type GenerationEvent, type Project, type Section } from "@/lib/api";

export interface LiveSource {
  number: number;
  filename: string;
  location: string;
}

export interface LiveGeneration {
  sectionId: string;
  text: string; // raw text so far, with [n] source markers
  sources: LiveSource[];
}

/** Streams sections one at a time and keeps the project cache in sync. */
export function useGeneration(projectId: string) {
  const queryClient = useQueryClient();
  const [live, setLive] = useState<LiveGeneration | null>(null);
  const [queue, setQueue] = useState<string[]>([]);
  const abortRef = useRef<AbortController | null>(null);
  const stoppedRef = useRef(false);

  const patchSection = useCallback(
    (section: Partial<Section> & { id: string }) => {
      queryClient.setQueryData<Project>(["project", projectId], (p) =>
        p ? { ...p, sections: p.sections.map((s) => (s.id === section.id ? { ...s, ...section } : s)) } : p,
      );
    },
    [projectId, queryClient],
  );

  const runOne = useCallback(
    async (sectionId: string): Promise<boolean> => {
      const controller = new AbortController();
      abortRef.current = controller;
      setLive({ sectionId, text: "", sources: [] });
      patchSection({ id: sectionId, status: "generating", error: null });
      let ok = false;
      try {
        await streamGeneration(
          projectId,
          sectionId,
          (event: GenerationEvent) => {
            if (event.type === "sources") setLive((l) => (l ? { ...l, sources: event.sources } : l));
            else if (event.type === "delta") setLive((l) => (l ? { ...l, text: l.text + event.text } : l));
            else if (event.type === "done") {
              patchSection(event.section);
              ok = true;
            } else if (event.type === "error") {
              toast.error("Couldn't write this section", { description: event.message });
            }
          },
          controller.signal,
        );
      } catch (e) {
        toast.error("Couldn't write this section", { description: e instanceof ApiError ? e.message : String(e) });
      } finally {
        abortRef.current = null;
        setLive(null);
        // Pick up the saved state (error message, or previous content after a stop).
        await queryClient.invalidateQueries({ queryKey: ["project", projectId] });
      }
      return ok;
    },
    [patchSection, projectId, queryClient],
  );

  /** Write the given sections in order; stops early if one fails or the user presses Stop. */
  const generate = useCallback(
    async (sectionIds: string[]) => {
      if (!sectionIds.length || abortRef.current) return;
      stoppedRef.current = false;
      setQueue(sectionIds.slice(1));
      for (let i = 0; i < sectionIds.length; i++) {
        setQueue(sectionIds.slice(i + 1));
        const ok = await runOne(sectionIds[i]);
        if (!ok || stoppedRef.current) break;
      }
      setQueue([]);
    },
    [runOne],
  );

  const stop = useCallback(() => {
    stoppedRef.current = true;
    abortRef.current?.abort();
  }, []);

  return { live, queue, busy: live !== null, generate, stop };
}
