
import { formatLabel } from "@/utils/formatters"

const statusStyles: Record<string, string> = {
  completed: "bg-emerald-50 text-emerald-700",
  finalized: "bg-emerald-50 text-emerald-700",
  issued: "bg-emerald-50 text-emerald-700",
  confirmed: "bg-emerald-50 text-emerald-700",
  normal: "bg-emerald-50 text-emerald-700",
  success: "bg-emerald-50 text-emerald-700",

  pending: "bg-amber-50 text-amber-700",
  processing: "bg-amber-50 text-amber-700",
  moderate: "bg-amber-50 text-amber-700",

  scheduled: "bg-blue-50 text-blue-700",
  accepted: "bg-blue-50 text-blue-700",
  in_progress: "bg-blue-50 text-blue-700",
  amended: "bg-blue-50 text-blue-700",
  active: "bg-blue-50 text-blue-700",

  overdue: "bg-red-50 text-red-700",
  critical: "bg-red-50 text-red-700",
  severe: "bg-red-50 text-red-700",
  urgent: "bg-red-50 text-red-700",
  emergency: "bg-red-50 text-red-700",
  abnormal: "bg-red-50 text-red-700",
  no_show: "bg-red-50 text-red-700",

  cancelled: "bg-slate-100 text-slate-600",
  declined: "bg-slate-100 text-slate-600",
  inactive: "bg-slate-100 text-slate-600",
}

export function StatusBadge({
  status,
}: {
  status: string
}) {
  const style =
    statusStyles[status.toLowerCase()] ??
    "bg-slate-100 text-slate-600"

  return (
    <span
      className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${style}`}
    >
      {formatLabel(status)}
    </span>
  )
}
