"use client";

import { Fragment, useEffect, useRef, useState, type ReactNode } from "react";
import { FileText } from "lucide-react";
import { cn } from "@/lib/utils";

/** Renders the Markdown subset the writer produces, with [^n] citations as clickable chips. */

export interface CitationInfo {
  filename: string;
  location: string;
  snippet?: string;
}

type Block = { kind: "paragraph" | "heading" | "bullet" | "number"; text: string; level: number };

function parseBlocks(markdown: string): Block[] {
  const blocks: Block[] = [];
  let paragraph: string[] = [];
  const flush = () => {
    if (paragraph.length) blocks.push({ kind: "paragraph", text: paragraph.join(" "), level: 0 });
    paragraph = [];
  };
  for (const raw of markdown.split("\n")) {
    const line = raw.trim();
    let m: RegExpMatchArray | null;
    if (!line) flush();
    else if ((m = line.match(/^(#{1,6})\s+(.*)/))) {
      flush();
      blocks.push({ kind: "heading", text: m[2], level: m[1].length });
    } else if ((m = line.match(/^[-*•]\s+(.*)/))) {
      flush();
      blocks.push({ kind: "bullet", text: m[1], level: 0 });
    } else if ((m = line.match(/^\d+[.)]\s+(.*)/))) {
      flush();
      blocks.push({ kind: "number", text: m[1], level: 0 });
    } else paragraph.push(line);
  }
  flush();
  return blocks;
}

const INLINE = /(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|_[^_\s][^_]*_|\[\^\d+\])/g;

function Inline({ text, cite }: { text: string; cite: (n: number) => CitationInfo | undefined }) {
  const parts = text.split(INLINE).filter(Boolean);
  return (
    <>
      {parts.map((part, i) => {
        const m = part.match(/^\[\^(\d+)\]$/);
        if (m) return <CitationChip key={i} number={Number(m[1])} info={cite(Number(m[1]))} />;
        if (part.startsWith("**") && part.endsWith("**")) return <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>;
        if ((part.startsWith("*") && part.endsWith("*")) || (part.startsWith("_") && part.endsWith("_")))
          return <em key={i}>{part.slice(1, -1)}</em>;
        // Drop the space before a citation so the chip hugs the word.
        const next = parts[i + 1];
        return <Fragment key={i}>{next && /^\[\^\d+\]$/.test(next) ? part.replace(/\s+$/, "") : part}</Fragment>;
      })}
    </>
  );
}

export function Markdown({
  text,
  cite,
  className,
  trailing,
}: {
  text: string;
  cite: (n: number) => CitationInfo | undefined;
  className?: string;
  trailing?: ReactNode; // e.g. a blinking cursor while streaming
}) {
  const blocks = parseBlocks(text);
  const out: ReactNode[] = [];
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i];
    const last = i === blocks.length - 1;
    if (b.kind === "bullet" || b.kind === "number") {
      const items: Block[] = [];
      while (i < blocks.length && blocks[i].kind === b.kind) items.push(blocks[i++]);
      i--;
      const List = b.kind === "bullet" ? "ul" : "ol";
      out.push(
        <List key={i} className={cn("my-3 space-y-1.5 pl-5", b.kind === "bullet" ? "list-disc" : "list-decimal", "marker:text-muted-foreground")}>
          {items.map((it, j) => (
            <li key={j} className="pl-1">
              <Inline text={it.text} cite={cite} />
              {i === blocks.length - 1 && j === items.length - 1 && trailing}
            </li>
          ))}
        </List>,
      );
    } else if (b.kind === "heading") {
      out.push(
        <h4 key={i} className="mt-5 mb-2 text-[15px] font-semibold tracking-tight">
          <Inline text={b.text} cite={cite} />
        </h4>,
      );
    } else {
      out.push(
        <p key={i} className="my-3 leading-7">
          <Inline text={b.text} cite={cite} />
          {last && trailing}
        </p>,
      );
    }
  }
  if (!blocks.length && trailing) out.push(<p key="t">{trailing}</p>);
  return <div className={cn("text-[15px] text-foreground/90", className)}>{out}</div>;
}

export function CitationChip({ number, info }: { number: number; info?: CitationInfo }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => ref.current && !ref.current.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", esc);
    };
  }, [open]);

  return (
    <span ref={ref} className="relative inline-block -translate-y-1.5 align-baseline">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-label={info ? `Source ${number}: ${info.filename}` : `Source ${number}`}
        className={cn(
          "ml-0.5 inline-flex h-4 min-w-4 cursor-pointer items-center justify-center rounded px-1 text-[10px] leading-none font-semibold transition-colors",
          open ? "bg-brand text-brand-foreground" : "bg-brand-soft text-brand hover:bg-brand hover:text-brand-foreground",
        )}
      >
        {number}
      </button>
      {open && info && (
        <span className="absolute top-6 left-1/2 z-30 block w-80 -translate-x-1/2 animate-fade-in rounded-xl border border-border bg-surface-raised p-3 text-left align-baseline text-xs leading-relaxed shadow-xl">
          <span className="mb-1.5 flex items-center gap-1.5 font-medium text-foreground">
            <FileText className="h-3.5 w-3.5 shrink-0 text-brand" />
            <span className="truncate">{info.filename}</span>
            {info.location && <span className="shrink-0 text-muted-foreground">· {info.location}</span>}
          </span>
          {info.snippet ? (
            <span className="block border-l-2 border-brand/40 pl-2 text-muted-foreground italic">“{info.snippet}”</span>
          ) : (
            <span className="block text-muted-foreground">Passage used while writing.</span>
          )}
        </span>
      )}
    </span>
  );
}
