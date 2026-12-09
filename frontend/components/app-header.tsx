import Link from "next/link";
import { FileStack } from "lucide-react";
import { ModelStatus } from "@/components/model-status";
import { ThemeToggle } from "@/components/theme";

export function AppHeader({ nav }: { nav?: { href: string; label: string }[] }) {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-[1600px] items-center gap-6 px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand text-brand-foreground shadow-sm">
            <FileStack className="h-4 w-4" />
          </span>
          <span className="hidden sm:inline">AI Template Engine</span>
        </Link>
        {nav && (
          <nav className="flex items-center gap-1 text-sm">
            {nav.map((item) => (
              <Link key={item.href} href={item.href} className="rounded-md px-2.5 py-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground">
                {item.label}
              </Link>
            ))}
          </nav>
        )}
        <div className="ml-auto flex items-center gap-3">
          <ModelStatus />
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
