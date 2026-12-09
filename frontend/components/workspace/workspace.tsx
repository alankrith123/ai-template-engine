"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, BookOpen, Files, ListTree, Sparkles, Square, TriangleAlert } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, EmptyState, Skeleton } from "@/components/ui/primitives";
import { api, ApiError, type Project } from "@/lib/api";
import { cn } from "@/lib/utils";
import { DocumentView } from "./document-view";
import { ExportMenu } from "./export-menu";
import { OutlinePanel } from "./outline-panel";
import { SourcesPanel } from "./sources-panel";
import { useGeneration } from "./use-generation";

type Tab = "sources" | "outline" | "document";

export function Workspace({ projectId }: { projectId: string }) {
  const [tab, setTab] = useState<Tab>("document");
  const { data: project, error, isLoading } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => api.getProject(projectId),
    // Poll while documents are being processed so their status updates live.
    refetchInterval: (q) => (q.state.data?.documents.some((d) => d.status === "queued" || d.status === "processing") ? 1500 : false),
  });
  const gen = useGeneration(projectId);
  const { data: llm } = useQuery({ queryKey: ["llm-status"], queryFn: api.llmStatus, refetchInterval: 30_000 });
  const aiReady = llm?.ready ?? true; // don't block while the first check is in flight

  if (isLoading) return <WorkspaceSkeleton />;
  if (error || !project) {
    const notFound = error instanceof ApiError && error.status === 404;
    return (
      <EmptyState
        className="py-24"
        title={notFound ? "Project not found" : "Couldn't load the project"}
        description={notFound ? "It may have been deleted." : (error as Error)?.message}
        action={
          <Link href="/">
            <Button variant="secondary">
              <ArrowLeft className="h-4 w-4" /> All projects
            </Button>
          </Link>
        }
      />
    );
  }

  const sections = [...project.sections].sort((a, b) => a.position - b.position);
  const unwritten = sections.filter((s) => !s.content.trim()).map((s) => s.id);
  const hasDocs = project.documents.some((d) => d.status === "ready");

  const panels: Record<Tab, { title: string; icon: typeof Files; badge?: string }> = {
    sources: { title: "Sources", icon: Files, badge: String(project.documents.length) },
    outline: { title: "Outline", icon: ListTree, badge: `${sections.length - unwritten.length}/${sections.length}` },
    document: { title: "Document", icon: BookOpen },
  };

  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col">
      <div className="flex items-center gap-3 border-b border-border bg-surface/60 px-4 py-2.5 sm:px-6">
        <Link href="/" className="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground" title="All projects">
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <ProjectTitle project={project} />
        <div className="ml-auto flex items-center gap-2">
          {gen.busy ? (
            <Button variant="secondary" onClick={gen.stop}>
              <Square className="h-3.5 w-3.5 fill-current" /> Stop
              {gen.queue.length > 0 && <span className="text-muted-foreground">· {gen.queue.length} queued</span>}
            </Button>
          ) : (
            <Button
              onClick={() => gen.generate(unwritten.length ? unwritten : sections.map((s) => s.id))}
              disabled={!hasDocs || !sections.length || !aiReady}
              title={!aiReady ? "The AI model is unavailable" : hasDocs ? undefined : "Upload a source document first"}
            >
              <Sparkles className="h-4 w-4" />
              <span className="hidden sm:inline">
                {unwritten.length ? (unwritten.length === sections.length ? "Write all" : `Write ${unwritten.length} remaining`) : "Rewrite all"}
              </span>
            </Button>
          )}
          <ExportMenu project={project} disabled={gen.busy} />
        </div>
      </div>

      {!aiReady && llm && (
        <div className="flex items-center gap-2 border-b border-warning/30 bg-warning-soft px-4 py-2 text-sm text-warning sm:px-6">
          <TriangleAlert className="h-4 w-4 shrink-0" />
          <span>
            <span className="font-medium">The AI model isn&apos;t available, so writing is paused.</span> {llm.detail}
          </span>
        </div>
      )}

      {/* Tabs on small screens */}
      <div className="flex border-b border-border lg:hidden">
        {(Object.keys(panels) as Tab[]).map((t) => {
          const { title, icon: Icon, badge } = panels[t];
          return (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={cn(
                "flex flex-1 cursor-pointer items-center justify-center gap-1.5 border-b-2 py-2.5 text-sm",
                tab === t ? "border-brand font-medium text-foreground" : "border-transparent text-muted-foreground",
              )}
            >
              <Icon className="h-4 w-4" /> {title} {badge && <span className="text-xs text-muted-foreground">{badge}</span>}
            </button>
          );
        })}
      </div>

      <div className="flex min-h-0 flex-1 gap-3 p-3 lg:gap-4 lg:p-4">
        <Panel {...panels.sources} className={cn("lg:flex lg:w-72 xl:w-80", tab === "sources" ? "flex flex-1 lg:flex-none" : "hidden")}>
          <SourcesPanel project={project} />
        </Panel>
        <Panel {...panels.outline} className={cn("lg:flex lg:w-[340px] xl:w-[380px]", tab === "outline" ? "flex flex-1 lg:flex-none" : "hidden")}>
          <OutlinePanel project={project} busy={gen.busy || !aiReady} aiReady={aiReady} liveSectionId={gen.live?.sectionId} onGenerate={gen.generate} />
        </Panel>
        <Card className={cn("min-w-0 flex-1 overflow-y-auto lg:block", tab === "document" ? "block" : "hidden")}>
          <DocumentView project={project} live={gen.live} queue={gen.queue} busy={gen.busy || !aiReady} onGenerate={gen.generate} />
        </Card>
      </div>
    </div>
  );
}

function Panel({
  title,
  icon: Icon,
  badge,
  className,
  children,
}: {
  title: string;
  icon: typeof Files;
  badge?: string;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <Card className={cn("min-h-0 shrink-0 flex-col overflow-hidden", className)}>
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <Icon className="h-4 w-4 text-muted-foreground" />
        <h2 className="text-sm font-semibold">{title}</h2>
        {badge && <span className="ml-auto rounded-full bg-muted px-2 py-0.5 text-[11px] text-muted-foreground">{badge}</span>}
      </div>
      <div className="min-h-0 flex-1">{children}</div>
    </Card>
  );
}

function ProjectTitle({ project }: { project: Project }) {
  const queryClient = useQueryClient();
  const rename = useMutation({
    mutationFn: (name: string) => api.updateProject(project.id, { name }),
    onSuccess: (p) => queryClient.setQueryData(["project", project.id], p),
    onError: (e: Error) => toast.error("Couldn't rename", { description: e.message }),
  });
  return (
    <input
      key={project.name}
      defaultValue={project.name}
      aria-label="Project name"
      onBlur={(e) => {
        const v = e.target.value.trim();
        if (v && v !== project.name) rename.mutate(v);
        else e.target.value = project.name;
      }}
      onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
      className="min-w-0 flex-1 truncate rounded-md bg-transparent px-1.5 py-1 text-base font-semibold outline-none hover:bg-muted focus:bg-muted focus:ring-2 focus:ring-ring/30"
    />
  );
}

function WorkspaceSkeleton() {
  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col">
      <div className="flex items-center gap-3 border-b border-border px-6 py-3">
        <Skeleton className="h-6 w-56" />
        <Skeleton className="ml-auto h-9 w-28" />
        <Skeleton className="h-9 w-24" />
      </div>
      <div className="flex flex-1 gap-4 p-4">
        <Skeleton className="hidden w-80 rounded-xl lg:block" />
        <Skeleton className="hidden w-[380px] rounded-xl lg:block" />
        <Skeleton className="flex-1 rounded-xl" />
      </div>
    </div>
  );
}
