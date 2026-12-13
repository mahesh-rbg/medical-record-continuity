
import { FolderOpen } from "lucide-react"

interface EmptyStateProps {
  title?: string
  message?: string
}

export function EmptyState({
  title = "No records available",
  message = "Information will appear here when records are available.",
}: EmptyStateProps) {
  return (
    <div className="flex min-h-48 flex-col items-center justify-center gap-3 rounded-xl border border-dashed bg-white p-8 text-center">
      <div className="rounded-full bg-slate-100 p-4">
        <FolderOpen className="size-7 text-slate-400" />
      </div>

      <h3 className="font-semibold text-slate-800">
        {title}
      </h3>

      <p className="max-w-md text-sm text-slate-500">
        {message}
      </p>
    </div>
  )
}
