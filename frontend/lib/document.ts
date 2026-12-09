import type { Citation, Section } from "@/lib/api";

/** Same rules as backend/app/core/document.py: document-wide citation numbers in reading order. */

export interface Reference {
  number: number;
  filename: string;
  location: string;
  snippet: string;
}

export interface AssembledSection {
  section: Section;
  text: string; // markdown with document-wide [^n] markers
}

const FOOTNOTE = /\[\^(\d+)\]/g;

export function assemble(sections: Section[]): { sections: AssembledSection[]; references: Reference[] } {
  const numbers = new Map<string, number>();
  const references: Reference[] = [];
  const out = [...sections]
    .sort((a, b) => a.position - b.position)
    .map((section) => {
      const local = new Map<number, Citation>(section.citations.map((c) => [c.number, c]));
      const text = (section.content || "")
        .replace(FOOTNOTE, (_m, n: string) => {
          const c = local.get(Number(n));
          if (!c) return "";
          const key = `${c.document_id ?? c.filename}|${c.location}`;
          if (!numbers.has(key)) {
            numbers.set(key, numbers.size + 1);
            references.push({ number: numbers.size, filename: c.filename, location: c.location, snippet: c.snippet });
          }
          return `[^${numbers.get(key)}]`;
        })
        .replace(/(\[\^\d+\])(?:\1)+/g, "$1")
        .trim();
      return { section, text };
    });
  return { sections: out, references };
}

export function referenceLabel(ref: Pick<Reference, "filename" | "location">): string {
  return ref.location ? `${ref.filename}, ${ref.location}` : ref.filename;
}

export function wordCount(markdown: string): number {
  return markdown.replace(/\[\^\d+\]/g, "").split(/\s+/).filter(Boolean).length;
}

/** The whole document as Markdown with footnote-style references (GitHub renders [^n] footnotes). */
export function toMarkdown(project: { name: string; description: string; sections: Section[] }): string {
  const { sections, references } = assemble(project.sections);
  const parts = [`# ${project.name}`];
  if (project.description) parts.push(project.description);
  for (const { section, text } of sections) parts.push(`## ${section.title}`, text || "_Not written yet._");
  if (references.length) parts.push("## References", references.map((r) => `[^${r.number}]: ${referenceLabel(r)}`).join("\n"));
  return parts.join("\n\n") + "\n";
}

/** Readable plain text: no Markdown emphasis, citations as [n]. */
export function toPlainText(markdown: string): string {
  return markdown
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/(^|\s)[*_](\S[^*_\n]*?)[*_](?=\W|$)/gm, "$1$2")
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/\s*\[\^(\d+)\]/g, " [$1]")
    .trim();
}
