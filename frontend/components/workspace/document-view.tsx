"use client";

import { useMemo, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Check, Copy, FileText, PenLine, Pencil, RotateCcw, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { Markdown, type CitationInfo } from "@/components/markdown";
import { Button } from "@/components/ui/button";
import { Badge, EmptyState, Textarea } from "@/components/ui/primitives";
import { api, type Project, type Section } from "@/lib/api";
import { assemble, referenceLabel, toPlainText, wordCount } from "@/lib/document";
import type { LiveGeneration } from "./use-generation";

export function DocumentView({
  project,
  live,
  queue,
  busy,
  onGenerate,
}: {
  project: Project;
  live: LiveGeneration | null;
  queue: string[];
  busy: boolean;
  onGenerate: (sectionIds: string[]) => void;
}) {
  const { sections, references } = useMemo(() => assemble(project.sections), [project.sections]);
  const refByNumber = useMemo(() => new Map(references.map((r) => [r.number, r])), [references]);
  const hasDocs = project.documents.some((d) => d.status === "ready");
  const written = sections.filter((s) => s.text).length;
  const words = sections.reduce((n, s) => n + wordCount(s.text), 0);

  if (!project.sections.length) {
    return (
      <EmptyState
        className="h-full"
        icon={<BookOpen className="h-5 w-5" />}
        title="The outline is empty"
        description="Add sections in the outline, or ask the assistant to draft one for you."
      />
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-6 py-10 sm:px-12">
      <header className="mb-8 border-b border-border pb-6">
        <h1 className="text-3xl font-bold tracking-tight">{project.name}</h1>
        {project.description && <p className="mt-2 text-muted-foreground">{project.description}</p>}
        <p className="mt-3 text-xs text-muted-foreground">
          {written} of {sections.length} sections written · {words.toLocaleString()} words · {references.length} sources cited
        </p>
      </header>

      {!hasDocs && (
        <div className="mb-8 rounded-xl border border-warning/30 bg-warning-soft px-4 py-3 text-sm text-warning">
          Upload at least one source document before writing. Every claim in the report cites your sources.
        </div>
      )}

      {sections.map(({ section, text }) => (
        <SectionBlock
          key={section.id}
          projectId={project.id}
          section={section}
          text={text}
          live={live?.sectionId === section.id ? live : null}
          queued={queue.includes(section.id)}
          canWrite={hasDocs && !busy}
          cite={(n) => refByNumber.get(n)}
          onGenerate={() => onGenerate([section.id])}
        />
      ))}

      {references.length > 0 && (
        <section className="mt-12 border-t border-border pt-6">
          <h2 className="mb-4 text-sm font-semibold tracking-wider text-muted-foreground uppercase">References</h2>
          <ol className="space-y-2.5">
            {references.map((r) => (
              <li key={r.number} id={`ref-${r.number}`} className="flex gap-3 text-sm">
                <span className="flex h-5 min-w-5 items-center justify-center rounded bg-brand-soft px-1 text-[11px] font-semibold text-brand">{r.number}</span>
                <div className="min-w-0">
                  <p className="flex items-center gap-1.5 font-medium">
                    <FileText className="h-3.5 w-3.5 shrink-0 text-muted-foreground" /> {referenceLabel(r)}
                  </p>
                  {r.snippet && <p className="mt-0.5 line-clamp-2 text-xs text-muted-foreground italic">“{r.snippet}”</p>}
                </div>
              </li>
            ))}
          </ol>
        </section>
      )}
    </div>
  );
}

function SectionBlock({
  projectId,
  section,
  text,
  live,
  queued,
  canWrite,
  cite,
  onGenerate,
}: {
  projectId: string;
  section: Section;
  text: string;
  live: LiveGeneration | null;
  queued: boolean;
  canWrite: boolean;
  cite: (n: number) => CitationInfo | undefined;
  onGenerate: () => void;
}) {
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: (content: string) => api.updateSection(projectId, section.id, { content }),
    onSuccess: (s) => {
      queryClient.setQueryData<Project>(["project", projectId], (p) => (p ? { ...p, sections: p.sections.map((x) => (x.id === s.id ? s : x)) } : p));
      setEditing(null);
      toast.success("Section saved");
    },
    onError: (e: Error) => toast.error("Couldn't save", { description: e.message }),
  });

  // While streaming, the model writes [n] source markers; show them as chips right away.
  const liveCite = (n: number): CitationInfo | undefined => {
    const s = live?.sources.find((x) => x.number === n);
    return s ? { filename: s.filename, location: s.location } : undefined;
  };
  // Models sometimes open by repeating the section title; the saved text drops it, so hide it here too.
  const liveBody = live?.text.replace(/^\s*[#*\s]*(.+?)[*:\s]*(\n|$)/, (line, first: string) =>
    first.trim().toLowerCase() === section.title.toLowerCase() ? "" : line,
  );
  const liveText = liveBody?.replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (_m, nums: string) =>
    nums
      .split(/\s*,\s*/)
      .map((n) => `[^${n}]`)
      .join(""),
  );

  return (
    <section className="group relative mb-10 scroll-mt-24" id={`section-${section.id}`}>
      <div className="mb-1 flex items-center gap-3">
        <h2 className="text-xl font-semibold tracking-tight">{section.title}</h2>
        {live && (
          <Badge tone="brand">
            <Sparkles className="h-3 w-3" /> Writing
          </Badge>
        )}
        {queued && <Badge>Queued</Badge>}
        {!live && editing === null && (
          <div className="ml-auto flex gap-1 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
            {text && (
              <Button
                variant="ghost"
                size="sm"
                title="Copy as plain text"
                onClick={() =>
                  navigator.clipboard.writeText(`${section.title}

${toPlainText(text)}`).then(
                    () => toast.success("Section copied"),
                    () => toast.error("Your browser blocked clipboard access"),
                  )
                }
              >
                <Copy className="h-3.5 w-3.5" /> Copy
              </Button>
            )}
            {text && (
              <Button variant="ghost" size="sm" onClick={() => setEditing(section.content)}>
                <Pencil className="h-3.5 w-3.5" /> Edit
              </Button>
            )}
            <Button variant="ghost" size="sm" disabled={!canWrite} onClick={onGenerate}>
              {text ? <RotateCcw className="h-3.5 w-3.5" /> : <PenLine className="h-3.5 w-3.5" />} {text ? "Rewrite" : "Write"}
            </Button>
          </div>
        )}
      </div>

      {live ? (
        <>
          {live.sources.length > 0 && (
            <p className="mb-1 text-xs text-muted-foreground">
              Using {live.sources.length} passages from {new Set(live.sources.map((s) => s.filename)).size} documents
            </p>
          )}
          <Markdown
            text={liveText || ""}
            cite={liveCite}
            trailing={<span className="ml-0.5 inline-block h-4 w-1.5 translate-y-0.5 animate-pulse rounded-sm bg-brand" />}
          />
        </>
      ) : editing !== null ? (
        <div className="mt-2 space-y-2">
          <Textarea value={editing} onChange={(e) => setEditing(e.target.value)} className="min-h-48 font-mono text-[13px]" autoFocus />
          <p className="text-xs text-muted-foreground">Markdown. Citation markers like [^1] point at this section&apos;s sources; keep them to keep the citation.</p>
          <div className="flex gap-2">
            <Button size="sm" onClick={() => save.mutate(editing)} loading={save.isPending}>
              <Check className="h-3.5 w-3.5" /> Save
            </Button>
            <Button size="sm" variant="secondary" onClick={() => setEditing(null)}>
              <X className="h-3.5 w-3.5" /> Cancel
            </Button>
          </div>
        </div>
      ) : text ? (
        <Markdown text={text} cite={cite} />
      ) : (
        <button
          type="button"
          disabled={!canWrite}
          onClick={onGenerate}
          className="mt-2 flex w-full cursor-pointer items-center gap-3 rounded-xl border border-dashed border-border px-4 py-5 text-left text-sm text-muted-foreground transition-colors enabled:hover:border-brand/40 enabled:hover:bg-brand-soft/40 disabled:cursor-not-allowed"
        >
          <Sparkles className="h-4 w-4 text-brand" />
          <span>
            {section.focus ? `Covers: ${section.focus}. ` : ""}
            <span className="font-medium text-foreground">{canWrite ? "Click to write this section." : "Not written yet."}</span>
          </span>
        </button>
      )}
      {section.status === "error" && section.error && !live && <p className="mt-2 text-xs text-danger">Last attempt failed: {section.error}</p>}
    </section>
  );
}
