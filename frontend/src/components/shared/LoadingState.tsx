
import { LoaderCircle } from "lucide-react"

export function LoadingState({
  message = "Loading your information...",
}: {
  message?: string
}) {
  return (
    <div
      role="status"
      className="flex min-h-48 flex-col items-center justify-center gap-3 rounded-xl border bg-white p-8"
    >
      <LoaderCircle className="size-8 animate-spin text-teal-600" />

      <p className="text-sm text-slate-500">
        {message}
      </p>
    </div>
  )
}
