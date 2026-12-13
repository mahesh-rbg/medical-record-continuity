
import {
  Hospital,
  FileText,
  Pill,
  FlaskConical,
  CalendarDays,
  ArrowRightLeft,
  CalendarClock,
  AlertCircle,
  ArrowUpRight,
} from "lucide-react"

import { Link } from "react-router-dom"

import type { DashboardCounts } from "@/types/patient"

const statistics = [
  {
    key: "hospital_visits",
    label: "Hospital visits",
    icon: Hospital,
    path: "visits",
    style: "bg-blue-50 text-blue-600",
  },
  {
    key: "medical_records",
    label: "Medical records",
    icon: FileText,
    path: "medical-records",
    style: "bg-teal-50 text-teal-600",
  },
  {
    key: "prescriptions",
    label: "Prescriptions",
    icon: Pill,
    path: "prescriptions",
    style: "bg-violet-50 text-violet-600",
  },
  {
    key: "lab_reports",
    label: "Lab reports",
    icon: FlaskConical,
    path: "lab-reports",
    style: "bg-cyan-50 text-cyan-600",
  },
  {
    key: "upcoming_appointments",
    label: "Upcoming appointments",
    icon: CalendarDays,
    path: "appointments",
    style: "bg-indigo-50 text-indigo-600",
  },
  {
    key: "active_referrals",
    label: "Active referrals",
    icon: ArrowRightLeft,
    path: "referrals",
    style: "bg-orange-50 text-orange-600",
  },
  {
    key: "pending_follow_ups",
    label: "Pending follow-ups",
    icon: CalendarClock,
    path: "follow-ups",
    style: "bg-amber-50 text-amber-600",
  },
  {
    key: "overdue_follow_ups",
    label: "Overdue follow-ups",
    icon: AlertCircle,
    path: "follow-ups",
    style: "bg-red-50 text-red-600",
  },
] as const

export function DashboardStats({
  counts,
}: {
  counts: DashboardCounts
}) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {statistics.map((item) => {
        const Icon = item.icon
        const count = counts[item.key]

        return (
          <Link
            key={item.key}
            to={`/patient/${item.path}`}
            className="group rounded-xl border bg-white p-5 shadow-sm transition-shadow hover:shadow-md"
          >
            <div className="mb-4 flex items-center justify-between">
              <div className={`rounded-xl p-3 ${item.style}`}>
                <Icon className="size-5" />
              </div>

              <ArrowUpRight className="size-4 text-slate-400 group-hover:text-teal-600" />
            </div>

            <p
              className={`text-3xl font-bold ${
                item.key === "overdue_follow_ups" && count > 0
                  ? "text-red-600"
                  : "text-slate-900"
              }`}
            >
              {count}
            </p>

            <p className="mt-1 text-sm text-slate-500">
              {item.label}
            </p>
          </Link>
        )
      })}
    </div>
  )
}
