"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ClipboardCopy, Download, FileText, History, Presentation, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Menu, MenuItem } from "@/components/ui/menu";
import { api, type ExportInfo, type Project } from "@/lib/api";
import { toMarkdown } from "@/lib/document";
import { formatBytes, timeAgo } from "@/lib/utils";

function download(projectId: string, exp: ExportInfo) {
  const a = document.createElement("a");
  a.href = api.downloadUrl(projectId, exp.id);
  a.download = exp.filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

export function ExportMenu({ project, disabled }: { project: Project; disabled?: boolean }) {
  const queryClient = useQueryClient();
  const hasContent = project.sections.some((s) => s.content.trim());
  const create = useMutation({
    mutationFn: (format: "docx" | "pptx") => api.createExport(project.id, format),
    onSuccess: (exp) => {
      queryClient.setQueryData<Project>(["project", project.id], (p) => (p ? { ...p, exports: [exp, ...p.exports] } : p));
      download(project.id, exp);
      toast.success(`${exp.format === "docx" ? "Word document" : "Slide deck"} ready`, { description: exp.filename });
    },
    onError: (e: Error) => toast.error("Export failed", { description: e.message }),
  });

  const [managing, setManaging] = useState(false);
  const copyMarkdown = async () => {
    try {
      await navigator.clipboard.writeText(toMarkdown(project));
      toast.success("Copied the document as Markdown");
    } catch {
      toast.error("Your browser blocked clipboard access");
    }
  };

  return (
    <>
    <Menu
      trigger={({ toggle }) => (
        <Button variant="secondary" onClick={toggle} loading={create.isPending} disabled={disabled} aria-label="Export">
          {!create.isPending && <Download className="h-4 w-4" />} <span className="hidden sm:inline">Export</span>
        </Button>
      )}
      className="w-72"
    >
      {(close) => (
        <>
          <MenuItem icon={<FileText />} hint=".docx" disabled={!hasContent} onClick={() => (close(), create.mutate("docx"))}>
            Word report
          </MenuItem>
          <MenuItem icon={<Presentation />} hint=".pptx" disabled={!hasContent} onClick={() => (close(), create.mutate("pptx"))}>
            Slide deck
          </MenuItem>
          <MenuItem icon={<ClipboardCopy />} hint=".md" disabled={!hasContent} onClick={() => (close(), copyMarkdown())}>
            Copy as Markdown
          </MenuItem>
          {!hasContent && <p className="px-2.5 py-1.5 text-xs text-muted-foreground">Write at least one section first.</p>}
          {project.exports.length > 0 && (
            <>
              <div className="my-1 border-t border-border" />
              <p className="px-2.5 pt-1 pb-1 text-[11px] font-medium tracking-wide text-muted-foreground uppercase">Recent exports</p>
              {project.exports.slice(0, 4).map((exp) => (
                <MenuItem key={exp.id} icon={exp.format === "docx" ? <FileText /> : <Presentation />} hint={timeAgo(exp.created_at)} onClick={() => (close(), download(project.id, exp))}>
                  <span className="block max-w-36 truncate text-xs">{exp.filename}</span>
                  <span className="block text-[11px] text-muted-foreground">{formatBytes(exp.size_bytes)}</span>
                </MenuItem>
              ))}
              <MenuItem icon={<History />} onClick={() => (close(), setManaging(true))}>
                All exports…
              </MenuItem>
            </>
          )}
        </>
      )}
    </Menu>
    <ExportsDialog project={project} open={managing} onClose={() => setManaging(false)} />
    </>
  );
}

function ExportsDialog({ project, open, onClose }: { project: Project; open: boolean; onClose: () => void }) {
  const queryClient = useQueryClient();
  const remove = useMutation({
    mutationFn: (exp: ExportInfo) => api.deleteExport(project.id, exp.id),
    onSuccess: (_r, exp) =>
      queryClient.setQueryData<Project>(["project", project.id], (p) => (p ? { ...p, exports: p.exports.filter((e) => e.id !== exp.id) } : p)),
    onError: (e: Error) => toast.error("Couldn't delete", { description: e.message }),
  });
  return (
    <Dialog open={open} onClose={onClose} title="Exports" description="Files you've exported from this project.">
      {project.exports.length === 0 ? (
        <p className="py-4 text-center text-sm text-muted-foreground">No exports yet.</p>
      ) : (
        <ul className="-mx-2 max-h-96 divide-y divide-border overflow-y-auto">
          {project.exports.map((exp) => (
            <li key={exp.id} className="flex items-center gap-3 px-2 py-2.5">
              {exp.format === "docx" ? <FileText className="h-4 w-4 shrink-0 text-brand" /> : <Presentation className="h-4 w-4 shrink-0 text-brand" />}
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{exp.filename}</p>
                <p className="text-xs text-muted-foreground">
                  {formatBytes(exp.size_bytes)} · {timeAgo(exp.created_at)}
                </p>
              </div>
              <Button variant="ghost" size="icon-sm" title="Download" onClick={() => download(project.id, exp)}>
                <Download className="h-3.5 w-3.5" />
              </Button>
              <Button variant="ghost" size="icon-sm" title="Delete" onClick={() => remove.mutate(exp)}>
                <Trash2 className="h-3.5 w-3.5" />
              </Button>
            </li>
          ))}
        </ul>
      )}
    </Dialog>
  );
}
