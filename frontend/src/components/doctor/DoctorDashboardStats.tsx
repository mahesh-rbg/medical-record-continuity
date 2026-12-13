
import {
  Hospital,
  CalendarDays,
  ClipboardCheck,
  ClipboardList,
  Users,
  ArrowRightLeft,
  CalendarClock,
  AlertCircle,
  Activity,
} from "lucide-react"

import type {
  DoctorDashboardCounts,
} from "@/types/doctor"

export function DoctorDashboardStats({
  counts,
}: {
  counts: DoctorDashboardCounts
}) {
  const statistics = [
    {
      label: "Today's visits",
      value: counts.todays_visits,
      icon: Hospital,
      color: "bg-teal-50 text-teal-700",
    },
    {
      label: "Total visits",
      value: counts.total_visits,
      icon: ClipboardList,
      color: "bg-blue-50 text-blue-700",
    },
    {
      label: "In-progress visits",
      value: counts.in_progress_visits,
      icon: Activity,
      color: "bg-indigo-50 text-indigo-700",
    },
    {
      label: "Completed visits",
      value: counts.completed_visits,
      icon: ClipboardCheck,
      color: "bg-emerald-50 text-emerald-700",
    },
    {
      label: "Upcoming appointments",
      value: counts.upcoming_appointments,
      icon: CalendarDays,
      color: "bg-violet-50 text-violet-700",
    },
    {
      label: "Active referrals",
      value: counts.active_referrals,
      icon: ArrowRightLeft,
      color: "bg-cyan-50 text-cyan-700",
    },
    {
      label: "Pending follow-ups",
      value: counts.pending_follow_ups,
      icon: CalendarClock,
      color: "bg-orange-50 text-orange-700",
    },
    {
      label: "Overdue follow-ups",
      value: counts.overdue_follow_ups,
      icon: AlertCircle,
      color: "bg-red-50 text-red-700",
    },
    {
      label: "Active patient access",
      value: counts.active_patient_access_grants,
      icon: Users,
      color: "bg-teal-50 text-teal-700",
    },
  ]

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {statistics.map((item) => {
        const Icon = item.icon

        return (
          <section
            key={item.label}
            className="rounded-xl border bg-white p-5 shadow-sm"
          >
            <div className="flex items-start justify-between gap-3">

              <div>
                <p className="text-sm text-slate-500">
                  {item.label}
                </p>

                <p className="mt-2 text-3xl font-bold tracking-tight tabular-nums">
                  {item.value}
                </p>
              </div>

              <div className={`rounded-xl p-3 ${item.color}`}>
                <Icon className="size-5" />
              </div>
            </div>
          </section>
        )
      })}
    </div>
  )
}
