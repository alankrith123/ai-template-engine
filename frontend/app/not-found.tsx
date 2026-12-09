import Link from "next/link";
import { FileQuestion } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/primitives";

export default function NotFound() {
  return (
    <EmptyState
      className="py-28"
      icon={<FileQuestion className="h-5 w-5" />}
      title="Page not found"
      description="The page you're looking for doesn't exist or was moved."
      action={
        <Link href="/">
          <Button variant="secondary">Back to projects</Button>
        </Link>
      }
    />
  );
}
