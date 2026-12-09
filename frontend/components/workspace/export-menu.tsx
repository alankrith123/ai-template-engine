"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Download, FileText, Presentation } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Menu, MenuItem } from "@/components/ui/menu";
import { api, type ExportInfo, type Project } from "@/lib/api";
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

  return (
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
            </>
          )}
        </>
      )}
    </Menu>
  );
}
