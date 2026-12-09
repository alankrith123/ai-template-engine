"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { BarChart3, BookOpen, Check, FilePlus2, Lightbulb } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input, Label, Textarea } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

const PRESET_ICONS: Record<string, typeof BarChart3> = {
  business_report: BarChart3,
  research_summary: BookOpen,
  project_proposal: Lightbulb,
  blank: FilePlus2,
};

export function NewProjectDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const router = useRouter();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [preset, setPreset] = useState("business_report");
  const { data: presets } = useQuery({ queryKey: ["presets"], queryFn: api.presets, staleTime: Infinity });

  const create = useMutation({
    mutationFn: () => api.createProject({ name: name.trim(), description: description.trim(), preset }),
    onSuccess: (p) => {
      onClose();
      router.push(`/projects/${p.id}`);
    },
    onError: (e: Error) => toast.error("Couldn't create the project", { description: e.message }),
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (name.trim()) create.mutate();
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="New project"
      description="A project holds your source documents, an outline and the report written from them."
      className="max-w-xl"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" form="new-project" loading={create.isPending} disabled={!name.trim()}>
            Create project
          </Button>
        </>
      }
    >
      <form id="new-project" onSubmit={submit} className="space-y-4">
        <div>
          <Label htmlFor="np-name">Name</Label>
          <Input id="np-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Q3 market review" autoFocus maxLength={200} />
        </div>
        <div>
          <Label htmlFor="np-desc">What is it for? (optional)</Label>
          <Textarea
            id="np-desc"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Summarise the quarter's results and risks for the leadership team"
            className="min-h-16"
            maxLength={2000}
          />
        </div>
        <div>
          <Label>Start from</Label>
          <div className="grid gap-2 sm:grid-cols-2">
            {(presets ?? []).map((p) => {
              const Icon = PRESET_ICONS[p.id] ?? FilePlus2;
              const selected = p.id === preset;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setPreset(p.id)}
                  className={cn(
                    "relative flex cursor-pointer items-start gap-3 rounded-xl border p-3 text-left transition-colors",
                    selected ? "border-brand bg-brand-soft/60 ring-1 ring-brand" : "border-border hover:bg-muted/60",
                  )}
                >
                  <Icon className={cn("mt-0.5 h-4 w-4 shrink-0", selected ? "text-brand" : "text-muted-foreground")} />
                  <span className="min-w-0">
                    <span className="block text-sm font-medium">{p.name}</span>
                    <span className="block text-xs text-muted-foreground">
                      {p.sections.length ? `${p.sections.length} sections · ${p.sections.map((s) => s.title).slice(0, 3).join(", ")}…` : p.description}
                    </span>
                  </span>
                  {selected && <Check className="absolute top-3 right-3 h-3.5 w-3.5 text-brand" />}
                </button>
              );
            })}
          </div>
        </div>
      </form>
    </Dialog>
  );
}
