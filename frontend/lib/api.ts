/** Typed client for the FastAPI backend (proxied at /api by next.config.ts). */

export type Length = "short" | "medium" | "long";

export interface Citation {
  number: number;
  document_id: string | null;
  filename: string;
  location: string;
  snippet: string;
  chunk_id: number | null;
  score: number | null;
}

export interface Section {
  id: string;
  position: number;
  title: string;
  tone: string;
  length: Length;
  focus: string;
  content: string;
  citations: Citation[];
  status: "empty" | "generating" | "done" | "error";
  error: string | null;
  generated_at: string | null;
}

export interface DocumentInfo {
  id: string;
  filename: string;
  file_type: string;
  size_bytes: number;
  status: "queued" | "processing" | "ready" | "failed";
  error: string | null;
  chunk_count: number;
  created_at: string;
}

export interface ExportInfo {
  id: string;
  format: "docx" | "pptx";
  filename: string;
  size_bytes: number;
  created_at: string;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  tone: string;
  output_formats: string[];
  created_at: string;
  updated_at: string;
  sections: Section[];
  documents: DocumentInfo[];
  exports: ExportInfo[];
}

export interface ProjectSummary {
  id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  document_count: number;
  section_count: number;
  generated_count: number;
}

export interface Preset {
  id: string;
  name: string;
  description: string;
  sections: Pick<Section, "title" | "tone" | "length" | "focus">[];
}

export interface LLMStatus {
  provider: string;
  model: string;
  ready: boolean;
  detail: string;
}

export interface SearchHit {
  chunk_id: number;
  document_id: string;
  filename: string;
  location: string;
  text: string;
  score: number;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

async function errorMessage(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return body.detail.map((d: { msg: string }) => d.msg).join("; ");
  } catch {
    /* not JSON */
  }
  if (res.status >= 500) return "The server had a problem. Is the backend running?";
  return `Request failed (${res.status})`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, init);
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running.", 0);
  }
  if (!res.ok) throw new ApiError(await errorMessage(res), res.status);
  return (res.status === 204 ? undefined : await res.json()) as T;
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const api = {
  llmStatus: () => request<LLMStatus>("/llm/status"),
  presets: () => request<Preset[]>("/presets"),

  listProjects: () => request<ProjectSummary[]>("/projects"),
  getProject: (id: string) => request<Project>(`/projects/${id}`),
  createProject: (body: { name: string; description?: string; preset: string }) => request<Project>("/projects", json("POST", body)),
  updateProject: (id: string, body: Partial<Pick<Project, "name" | "description" | "tone">>) =>
    request<Project>(`/projects/${id}`, json("PATCH", body)),
  deleteProject: (id: string) => request<void>(`/projects/${id}`, { method: "DELETE" }),

  addSection: (projectId: string, body: Partial<Section> & { title: string; position?: number }) =>
    request<Section>(`/projects/${projectId}/sections`, json("POST", body)),
  updateSection: (projectId: string, sectionId: string, body: Partial<Pick<Section, "title" | "tone" | "length" | "focus" | "content">>) =>
    request<Section>(`/projects/${projectId}/sections/${sectionId}`, json("PATCH", body)),
  deleteSection: (projectId: string, sectionId: string) =>
    request<void>(`/projects/${projectId}/sections/${sectionId}`, { method: "DELETE" }),
  reorderSections: (projectId: string, sectionIds: string[]) =>
    request<Section[]>(`/projects/${projectId}/sections/order`, json("PUT", { section_ids: sectionIds })),
  outlineAssist: (projectId: string, instruction: string) =>
    request<{ message: string; project: Project }>(`/projects/${projectId}/outline/assist`, json("POST", { instruction })),

  uploadDocuments: (projectId: string, files: File[]) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return request<DocumentInfo[]>(`/projects/${projectId}/documents`, { method: "POST", body: form });
  },
  retryDocument: (projectId: string, documentId: string) =>
    request<DocumentInfo>(`/projects/${projectId}/documents/${documentId}/retry`, { method: "POST" }),
  deleteDocument: (projectId: string, documentId: string) =>
    request<void>(`/projects/${projectId}/documents/${documentId}`, { method: "DELETE" }),
  search: (projectId: string, q: string) => request<SearchHit[]>(`/projects/${projectId}/search?q=${encodeURIComponent(q)}`),

  createExport: (projectId: string, format: "docx" | "pptx") =>
    request<ExportInfo>(`/projects/${projectId}/exports`, json("POST", { format })),
  deleteExport: (projectId: string, exportId: string) =>
    request<void>(`/projects/${projectId}/exports/${exportId}`, { method: "DELETE" }),
  downloadUrl: (projectId: string, exportId: string) => `/api/projects/${projectId}/exports/${exportId}/download`,
};

/* ---------- streaming generation (Server-Sent Events over POST) ---------- */

export type GenerationEvent =
  | { type: "sources"; sources: { number: number; filename: string; location: string; score: number }[] }
  | { type: "delta"; text: string }
  | { type: "done"; section: Section }
  | { type: "error"; message: string };

export async function streamGeneration(
  projectId: string,
  sectionId: string,
  onEvent: (event: GenerationEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  let res: Response;
  try {
    res = await fetch(`/api/projects/${projectId}/sections/${sectionId}/generate`, { ...json("POST", {}), signal });
  } catch (e) {
    if ((e as Error).name === "AbortError") return;
    throw new ApiError("Can't reach the server. Check that the backend is running.", 0);
  }
  if (!res.ok || !res.body) throw new ApiError(await errorMessage(res), res.status);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let boundary: number;
      while ((boundary = buffer.indexOf("\n\n")) !== -1) {
        const raw = buffer.slice(0, boundary);
        buffer = buffer.slice(boundary + 2);
        const data = raw
          .split("\n")
          .filter((l) => l.startsWith("data:"))
          .map((l) => l.slice(5).trimStart())
          .join("\n");
        if (data) onEvent(JSON.parse(data) as GenerationEvent);
      }
    }
  } catch (e) {
    if ((e as Error).name !== "AbortError") throw e;
  }
}
