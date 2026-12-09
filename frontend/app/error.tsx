"use client";

import { useEffect } from "react";
import Link from "next/link";
import { TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/primitives";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <EmptyState
      className="py-28"
      icon={<TriangleAlert className="h-5 w-5" />}
      title="Something went wrong"
      description="An unexpected error stopped this page. Your projects are saved on the server."
      action={
        <div className="flex gap-2">
          <Button onClick={reset}>Try again</Button>
          <Link href="/">
            <Button variant="secondary">Back to projects</Button>
          </Link>
        </div>
      }
    />
  );
}
