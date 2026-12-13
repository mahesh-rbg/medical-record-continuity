
import {
  LayoutDashboard,
  History,
  UserRound,
  Hospital,
  FileText,
  Pill,
  FlaskConical,
  CalendarDays,
  ArrowRightLeft,
  CalendarClock,
  Activity,
  ChartNoAxesCombined,
  ShieldAlert,
} from "lucide-react"

import { NavLink } from "react-router-dom"

const workspaceNavigation = [
  {
    path: "",
    label: "Overview",
    icon: LayoutDashboard,
  },
  {
    path: "timeline",
    label: "Medical timeline",
    icon: History,
  },
  {
    path: "profile",
    label: "Patient profile",
    icon: UserRound,
  },
  {
    path: "visits",
    label: "Hospital visits",
    icon: Hospital,
  },
  {
    path: "medical-records",
    label: "Medical records",
    icon: FileText,
  },
  {
    path: "prescriptions",
    label: "Prescriptions",
    icon: Pill,
  },
  {
    path: "lab-reports",
    label: "Lab reports",
    icon: FlaskConical,
  },
  {
    path: "appointments",
    label: "Appointments",
    icon: CalendarDays,
  },
  {
    path: "referrals",
    label: "Referrals",
    icon: ArrowRightLeft,
  },
  {
    path: "follow-ups",
    label: "Follow-ups",
    icon: CalendarClock,
  },
  {
    path: "vital-signs",
    label: "Vital signs",
    icon: Activity,
  },
  {
    path: "health-trends",
    label: "Health trends",
    icon: ChartNoAxesCombined,
  },
  {
    path: "allergies",
    label: "Allergies",
    icon: ShieldAlert,
  },
]

export function WorkspaceNavigation({
  grantId,
}: {
  grantId: number
}) {
  const base = `/doctor/workspace/${grantId}`

  return (
    <nav
      aria-label="Patient workspace navigation"
      className="flex flex-wrap gap-2 rounded-xl border bg-white p-3 shadow-sm"
    >
      {workspaceNavigation.map((item) => {
        const Icon = item.icon

        return (
          <NavLink
            key={item.path}
            end={item.path === ""}
            to={
              item.path
                ? `${base}/${item.path}`
                : base
            }
            className={({ isActive }) =>
              [
                "inline-flex items-center gap-2 rounded-lg px-3 py-2.5 text-xs font-medium transition-colors",
                isActive
                  ? "bg-teal-700 text-white"
                  : "text-slate-600 hover:bg-slate-100",
              ].join(" ")
            }
          >
            <Icon className="size-4" />
            {item.label}
          </NavLink>
        )
      })}
    </nav>
  )
}
