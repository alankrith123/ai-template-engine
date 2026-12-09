"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, CheckCircle2, CircleAlert, CircleDashed, Loader2, PenLine, Plus, Send, Sparkles, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input, Select, Textarea } from "@/components/ui/primitives";
import { api, type Length, type Project, type Section } from "@/lib/api";
import { cn } from "@/lib/utils";

const TONES = ["professional", "formal", "concise", "analytical", "persuasive", "neutral", "friendly", "technical"];
const SUGGESTIONS = ["Add a Risks section after the analysis", "Make every section shorter", "Turn this into a project proposal outline"];

export function OutlinePanel({
  project,
  busy,
  aiReady = true,
  liveSectionId,
  onGenerate,
}: {
  project: Project;
  busy: boolean;
  aiReady?: boolean;
  liveSectionId?: string;
  onGenerate: (sectionIds: string[]) => void;
}) {
  const queryClient = useQueryClient();
  const key = ["project", project.id];
  const setProject = (updater: (p: Project) => Project) => queryClient.setQueryData<Project>(key, (p) => (p ? updater(p) : p));

  const add = useMutation({
    mutationFn: () => api.addSection(project.id, { title: "New section", focus: "", length: "medium", tone: project.tone }),
    onSuccess: (s) => setProject((p) => ({ ...p, sections: [...p.sections, s] })),
    onError: (e: Error) => toast.error(e.message),
  });

  const move = useMutation({
    mutationFn: (ids: string[]) => api.reorderSections(project.id, ids),
    onMutate: (ids) => setProject((p) => ({ ...p, sections: ids.map((id, i) => ({ ...p.sections.find((s) => s.id === id)!, position: i })) })),
    onSuccess: (sections) => setProject((p) => ({ ...p, sections })),
    onError: (e: Error) => (toast.error(e.message), queryClient.invalidateQueries({ queryKey: key })),
  });

  const remove = useMutation({
    mutationFn: (id: string) => api.deleteSection(project.id, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key }),
    onError: (e: Error) => toast.error(e.message),
  });

  const sections = [...project.sections].sort((a, b) => a.position - b.position);
  const reorder = (index: number, delta: number) => {
    const ids = sections.map((s) => s.id);
    const [moved] = ids.splice(index, 1);
    ids.splice(index + delta, 0, moved);
    move.mutate(ids);
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 space-y-2 overflow-y-auto p-3">
        {sections.map((section, i) => (
          <SectionCard
            key={section.id}
            projectId={project.id}
            section={section}
            index={i}
            total={sections.length}
            live={liveSectionId === section.id}
            busy={busy}
            onMove={(d) => reorder(i, d)}
            onDelete={() => confirm(`Delete "${section.title}"${section.content ? " and its text" : ""}?`) && remove.mutate(section.id)}
            onGenerate={() => onGenerate([section.id])}
          />
        ))}
        <Button variant="secondary" className="w-full border-dashed" onClick={() => add.mutate()} loading={add.isPending}>
          <Plus className="h-4 w-4" /> Add section
        </Button>
      </div>
      <OutlineAssistant project={project} disabled={!aiReady} />
    </div>
  );
}

function StatusIcon({ section, live }: { section: Section; live: boolean }) {
  if (live || section.status === "generating") return <Loader2 className="h-4 w-4 animate-spin text-brand" aria-label="Writing" />;
  if (section.status === "done") return <CheckCircle2 className="h-4 w-4 text-success" aria-label="Written" />;
  if (section.status === "error") return <CircleAlert className="h-4 w-4 text-danger" aria-label="Failed" />;
  return <CircleDashed className="h-4 w-4 text-muted-foreground" aria-label="Not written" />;
}

function SectionCard({
  projectId,
  section,
  index,
  total,
  live,
  busy,
  onMove,
  onDelete,
  onGenerate,
}: {
  projectId: string;
  section: Section;
  index: number;
  total: number;
  live: boolean;
  busy: boolean;
  onMove: (delta: number) => void;
  onDelete: () => void;
  onGenerate: () => void;
}) {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const save = useMutation({
    mutationFn: (body: Partial<Pick<Section, "title" | "focus" | "tone" | "length">>) => api.updateSection(projectId, section.id, body),
    onSuccess: (s) =>
      queryClient.setQueryData<Project>(["project", projectId], (p) => (p ? { ...p, sections: p.sections.map((x) => (x.id === s.id ? s : x)) } : p)),
    onError: (e: Error) => toast.error("Couldn't save", { description: e.message }),
  });
  const saveIfChanged = (field: "title" | "focus" | "tone", value: string) => {
    const v = value.trim();
    if (v !== section[field] && (field !== "title" || v)) save.mutate({ [field]: v });
  };

  return (
    <div className={cn("group rounded-xl border bg-surface transition-shadow", live ? "border-brand shadow-md ring-2 ring-brand/15" : "border-border hover:shadow-sm")}>
      <div className="flex items-center gap-2 px-3 py-2.5">
        <StatusIcon section={section} live={live} />
        <button className="min-w-0 flex-1 cursor-pointer text-left" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
          <p className="truncate text-sm font-medium">{section.title}</p>
          <p className="truncate text-xs text-muted-foreground">
            {section.length} · {section.tone}
            {section.focus ? ` · ${section.focus}` : ""}
          </p>
        </button>
        <div className="hidden items-center group-focus-within:flex group-hover:flex">
          <Button variant="ghost" size="icon-sm" title="Move up" disabled={index === 0} onClick={() => onMove(-1)}>
            <ArrowUp className="h-3.5 w-3.5" />
          </Button>
          <Button variant="ghost" size="icon-sm" title="Move down" disabled={index === total - 1} onClick={() => onMove(1)}>
            <ArrowDown className="h-3.5 w-3.5" />
          </Button>
          <Button variant="ghost" size="icon-sm" title="Delete section" onClick={onDelete}>
            <Trash2 className="h-3.5 w-3.5" />
          </Button>
        </div>
        <Button variant="soft" size="sm" title={section.content ? "Rewrite" : "Write"} disabled={busy} onClick={onGenerate}>
          {section.content ? <PenLine className="h-3.5 w-3.5" /> : <Sparkles className="h-3.5 w-3.5" />}
          {section.content ? "Rewrite" : "Write"}
        </Button>
      </div>
      {section.status === "error" && section.error && !open && <p className="px-3 pb-2.5 text-xs text-danger">{section.error}</p>}
      {open && (
        <div key={`${section.title}|${section.focus}|${section.tone}`} className="space-y-2.5 border-t border-border px-3 py-3">
          <Input defaultValue={section.title} aria-label="Title" onBlur={(e) => saveIfChanged("title", e.target.value)} />
          <Textarea
            defaultValue={section.focus}
            placeholder="What should this section cover?"
            aria-label="Focus"
            className="min-h-16"
            onBlur={(e) => saveIfChanged("focus", e.target.value)}
          />
          <div className="grid grid-cols-2 gap-2">
            <Input list="tones" defaultValue={section.tone} aria-label="Tone" onBlur={(e) => saveIfChanged("tone", e.target.value)} />
            <Select
              value={section.length}
              aria-label="Length"
              title="Short ~120 words · Medium ~250 · Long ~450"
              onChange={(e) => save.mutate({ length: e.target.value as Length })}
            >
              <option value="short">Short</option>
              <option value="medium">Medium</option>
              <option value="long">Long</option>
            </Select>
          </div>
          <datalist id="tones">
            {TONES.map((t) => (
              <option key={t} value={t} />
            ))}
          </datalist>
        </div>
      )}
    </div>
  );
}

function OutlineAssistant({ project, disabled }: { project: Project; disabled?: boolean }) {
  const queryClient = useQueryClient();
  const [instruction, setInstruction] = useState("");
  const [reply, setReply] = useState<string | null>(null);
  const assist = useMutation({
    mutationFn: (text: string) => api.outlineAssist(project.id, text),
    onSuccess: (r) => {
      queryClient.setQueryData(["project", project.id], r.project);
      setReply(r.message);
      setInstruction("");
    },
    onError: (e: Error) => toast.error("The assistant couldn't change the outline", { description: e.message }),
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (instruction.trim().length > 1) assist.mutate(instruction.trim());
  };

  return (
    <div className="border-t border-border bg-muted/30 p-3">
      {reply && (
        <p className="mb-2 flex items-start gap-1.5 rounded-lg bg-brand-soft px-2.5 py-2 text-xs text-brand">
          <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0" /> {reply}
        </p>
      )}
      <form onSubmit={submit} className="relative">
        <Textarea
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && submit(e)}
          placeholder={disabled ? "The AI model is unavailable" : "Ask AI to change the outline…"}
          className="min-h-11 resize-none pr-11"
          rows={1}
          disabled={assist.isPending || disabled}
        />
        <Button type="submit" size="icon-sm" className="absolute right-2 bottom-2" loading={assist.isPending} disabled={disabled || instruction.trim().length < 2}>
          {!assist.isPending && <Send className="h-3.5 w-3.5" />}
        </Button>
      </form>
      {!reply && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setInstruction(s)}
              className="cursor-pointer rounded-full border border-border bg-surface px-2.5 py-1 text-[11px] text-muted-foreground transition-colors hover:border-brand/40 hover:text-foreground"
            >
              {s}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
