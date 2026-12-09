"use client";

import { useRef, useState, type DragEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, FileAudio, FileImage, FileSpreadsheet, FileText, Presentation, RotateCw, Trash2, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge, EmptyState, Spinner } from "@/components/ui/primitives";
import { api, type DocumentInfo, type Project } from "@/lib/api";
import { cn, formatBytes } from "@/lib/utils";
import { SourceSearch } from "./source-search";

const ACCEPT = ".pdf,.pptx,.xlsx,.csv,.docx,.txt,.md,.jpg,.jpeg,.png,.bmp,.mp3,.wav,.m4a,.mp4,.mov,.avi";

const ICONS: Record<string, typeof FileText> = {
  pptx: Presentation,
  excel: FileSpreadsheet,
  csv: FileSpreadsheet,
  image: FileImage,
  audio: FileAudio,
  video: FileAudio,
};

export function SourcesPanel({ project }: { project: Project }) {
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const key = ["project", project.id];

  const upload = useMutation({
    mutationFn: (files: File[]) => api.uploadDocuments(project.id, files),
    onSuccess: (docs) => {
      queryClient.setQueryData<Project>(key, (p) => (p ? { ...p, documents: [...p.documents, ...docs] } : p));
      toast.success(docs.length === 1 ? `Processing ${docs[0].filename}` : `Processing ${docs.length} files`);
    },
    onError: (e: Error) => toast.error("Upload failed", { description: e.message }),
  });

  const remove = useMutation({
    mutationFn: (doc: DocumentInfo) => api.deleteDocument(project.id, doc.id),
    onSuccess: (_r, doc) => queryClient.setQueryData<Project>(key, (p) => (p ? { ...p, documents: p.documents.filter((d) => d.id !== doc.id) } : p)),
    onError: (e: Error) => toast.error("Couldn't remove the file", { description: e.message }),
  });

  const retry = useMutation({
    mutationFn: (doc: DocumentInfo) => api.retryDocument(project.id, doc.id),
    onSuccess: (doc) => queryClient.setQueryData<Project>(key, (p) => (p ? { ...p, documents: p.documents.map((d) => (d.id === doc.id ? doc : d)) } : p)),
    onError: (e: Error) => toast.error("Retry failed", { description: e.message }),
  });

  const send = (list: FileList | null) => {
    const files = Array.from(list ?? []);
    if (files.length) upload.mutate(files);
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    send(e.dataTransfer.files);
  };

  const ready = project.documents.filter((d) => d.status === "ready");
  const chunks = ready.reduce((n, d) => n + d.chunk_count, 0);

  return (
    <div className="flex h-full flex-col">
      <div className="p-3">
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={cn(
            "flex w-full cursor-pointer flex-col items-center gap-1.5 rounded-xl border-2 border-dashed px-4 py-5 text-center transition-colors",
            dragging ? "border-brand bg-brand-soft" : "border-border hover:border-brand/50 hover:bg-muted/50",
          )}
        >
          {upload.isPending ? <Spinner className="h-5 w-5 text-brand" /> : <UploadCloud className="h-5 w-5 text-brand" />}
          <span className="text-sm font-medium">{upload.isPending ? "Uploading…" : "Drop files or click to upload"}</span>
          <span className="text-xs text-muted-foreground">PDF, Word, PowerPoint, Excel, CSV, text · up to 50 MB</span>
        </button>
        <input ref={inputRef} type="file" multiple accept={ACCEPT} className="hidden" onChange={(e) => (send(e.target.files), (e.target.value = ""))} />
      </div>

      {project.documents.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-5 w-5" />}
          title="No sources yet"
          description="Upload the documents the report should be based on. Every claim will cite them."
        />
      ) : (
        <>
          <div className="flex items-center justify-between px-4 pb-2 text-xs text-muted-foreground">
            <span>
              {ready.length} of {project.documents.length} ready
            </span>
            <span>{chunks} passages indexed</span>
          </div>
          <ul className="flex-1 space-y-1 overflow-y-auto px-2 pb-3">
            {project.documents.map((doc) => {
              const Icon = ICONS[doc.file_type] ?? FileText;
              return (
                <li key={doc.id} className="group rounded-lg px-2 py-2 transition-colors hover:bg-muted/60">
                  <div className="flex items-start gap-2.5">
                    <Icon className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium" title={doc.filename}>
                        {doc.filename}
                      </p>
                      <div className="mt-0.5 flex items-center gap-2 text-xs text-muted-foreground">
                        <StatusBadge doc={doc} />
                        <span>{formatBytes(doc.size_bytes)}</span>
                      </div>
                      {doc.status === "failed" && doc.error && <p className="mt-1 text-xs text-danger">{doc.error}</p>}
                    </div>
                    <div className="flex opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
                      {doc.status === "failed" && (
                        <Button variant="ghost" size="icon-sm" title="Retry" onClick={() => retry.mutate(doc)}>
                          <RotateCw className="h-3.5 w-3.5" />
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        title="Remove"
                        disabled={doc.status === "processing"}
                        onClick={() => confirm(`Remove ${doc.filename}? Sections already written keep their text.`) && remove.mutate(doc)}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
          {ready.length > 0 && <SourceSearch projectId={project.id} />}
        </>
      )}
    </div>
  );
}

function StatusBadge({ doc }: { doc: DocumentInfo }) {
  if (doc.status === "ready")
    return (
      <Badge tone="success">
        <CheckCircle2 className="h-3 w-3" /> {doc.chunk_count} {doc.chunk_count === 1 ? "passage" : "passages"}
      </Badge>
    );
  if (doc.status === "failed")
    return (
      <Badge tone="danger">
        <AlertCircle className="h-3 w-3" /> Failed
      </Badge>
    );
  return (
    <Badge tone="brand">
      <Spinner className="h-3 w-3 text-brand" /> {doc.status === "queued" ? "Queued" : "Processing"}
    </Badge>
  );
}
