"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileStack, FileText, ListTree, MoreHorizontal, Plus, Quote, Sparkles, Trash2, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import { NewProjectDialog } from "@/components/projects/new-project-dialog";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Menu, MenuItem } from "@/components/ui/menu";
import { Card, Skeleton } from "@/components/ui/primitives";
import { api, type ProjectSummary } from "@/lib/api";
import { timeAgo } from "@/lib/utils";

export default function ProjectsPage() {
  const [creating, setCreating] = useState(false);
  const { data: projects, isLoading, error } = useQuery({ queryKey: ["projects"], queryFn: api.listProjects });

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Projects</h1>
          <p className="mt-1 text-sm text-muted-foreground">Turn your documents into cited reports and slide decks.</p>
        </div>
        <Button onClick={() => setCreating(true)}>
          <Plus className="h-4 w-4" /> New project
        </Button>
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-40 rounded-xl" />
          ))}
        </div>
      ) : error ? (
        <Card className="p-6 text-sm">
          <p className="font-medium text-danger">Couldn&apos;t load your projects.</p>
          <p className="mt-1 text-muted-foreground">{(error as Error).message}</p>
        </Card>
      ) : projects && projects.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((p) => (
            <ProjectCard key={p.id} project={p} />
          ))}
          <button
            onClick={() => setCreating(true)}
            className="flex min-h-40 cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-border text-sm text-muted-foreground transition-colors hover:border-brand/50 hover:text-foreground"
          >
            <Plus className="h-5 w-5" /> New project
          </button>
        </div>
      ) : (
        <Welcome onCreate={() => setCreating(true)} />
      )}

      <NewProjectDialog open={creating} onClose={() => setCreating(false)} />
    </div>
  );
}

function ProjectCard({ project }: { project: ProjectSummary }) {
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const remove = useMutation({
    mutationFn: () => api.deleteProject(project.id),
    onSuccess: () => {
      queryClient.setQueryData<ProjectSummary[]>(["projects"], (list) => list?.filter((p) => p.id !== project.id));
      toast.success(`Deleted ${project.name}`);
    },
    onError: (e: Error) => toast.error("Couldn't delete", { description: e.message }),
  });
  const progress = project.section_count ? project.generated_count / project.section_count : 0;

  return (
    <Card className="group relative flex flex-col p-5 transition-shadow hover:shadow-md">
      <Link href={`/projects/${project.id}`} className="absolute inset-0 rounded-xl" aria-label={`Open ${project.name}`} />
      <div className="flex items-start gap-3">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand-soft text-brand">
          <FileStack className="h-4 w-4" />
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="truncate font-semibold">{project.name}</h3>
          <p className="text-xs text-muted-foreground">Updated {timeAgo(project.updated_at)}</p>
        </div>
        <div className="relative z-10">
          <Menu
            trigger={({ toggle }) => (
              <Button variant="ghost" size="icon-sm" onClick={toggle} aria-label="Project actions">
                <MoreHorizontal className="h-4 w-4" />
              </Button>
            )}
          >
            {(close) => (
              <MenuItem danger icon={<Trash2 />} onClick={() => (close(), setConfirming(true))}>
                Delete project
              </MenuItem>
            )}
          </Menu>
        </div>
      </div>
      <p className="mt-3 line-clamp-2 min-h-10 text-sm text-muted-foreground">{project.description || "No description"}</p>
      <div className="mt-4 flex items-center gap-4 text-xs text-muted-foreground">
        <span className="flex items-center gap-1">
          <FileText className="h-3.5 w-3.5" /> {project.document_count} sources
        </span>
        <span className="flex items-center gap-1">
          <ListTree className="h-3.5 w-3.5" /> {project.generated_count}/{project.section_count} written
        </span>
      </div>
      <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted">
        <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${Math.round(progress * 100)}%` }} />
      </div>

      <Dialog
        open={confirming}
        onClose={() => setConfirming(false)}
        title={`Delete "${project.name}"?`}
        description="Its uploaded files, outline, written sections and exports are removed for good."
        footer={
          <>
            <Button variant="secondary" onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate(undefined, { onSettled: () => setConfirming(false) })}>
              Delete
            </Button>
          </>
        }
      />
    </Card>
  );
}

function Welcome({ onCreate }: { onCreate: () => void }) {
  const steps = [
    { icon: UploadCloud, title: "Upload sources", text: "PDFs, Word, PowerPoint, Excel or text. They're indexed for search." },
    { icon: ListTree, title: "Shape the outline", text: "Start from a template, edit it, or ask the AI in plain English." },
    { icon: Sparkles, title: "Write with citations", text: "Each section is written from your sources, every claim cited." },
    { icon: Quote, title: "Export", text: "Download a Word report or a slide deck with references." },
  ];
  return (
    <Card className="overflow-hidden">
      <div className="bg-gradient-to-br from-brand-soft via-surface to-surface px-6 py-12 text-center sm:px-12">
        <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-brand text-brand-foreground shadow-lg shadow-brand/30">
          <FileStack className="h-6 w-6" />
        </span>
        <h2 className="mt-5 text-2xl font-bold tracking-tight">Reports that cite their sources</h2>
        <p className="mx-auto mt-2 max-w-xl text-muted-foreground">
          Upload your documents, describe the report you need, and let a local or cloud LLM write it, section by section, with a citation behind every claim.
        </p>
        <Button size="lg" className="mt-6" onClick={onCreate}>
          <Plus className="h-4 w-4" /> Create your first project
        </Button>
      </div>
      <div className="grid gap-px border-t border-border bg-border sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s, i) => (
          <div key={s.title} className="bg-surface p-5">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-muted text-xs text-muted-foreground">{i + 1}</span>
              <s.icon className="h-4 w-4 text-brand" /> {s.title}
            </div>
            <p className="mt-2 text-sm text-muted-foreground">{s.text}</p>
          </div>
        ))}
      </div>
    </Card>
  );
}
