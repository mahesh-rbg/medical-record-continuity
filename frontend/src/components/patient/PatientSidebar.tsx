
import {
  Activity,
  CalendarDays,
  CalendarClock,
  ChartNoAxesCombined,
  ClipboardList,
  FileText,
  FlaskConical,
  HeartPulse,
  History,
  Hospital,
  LayoutDashboard,
  LogOut,
  Pill,
  ShieldAlert,
  UserRound,
  ArrowRightLeft,
  X,
} from "lucide-react"

import { NavLink } from "react-router-dom"

const navigationGroups = [
  {
    title: "Overview",
    items: [
      {
        label: "Dashboard",
        path: "dashboard",
        icon: LayoutDashboard,
      },
      {
        label: "My profile",
        path: "profile",
        icon: UserRound,
      },
    ],
  },
  {
    title: "Medical history",
    items: [
      {
        label: "Hospital visits",
        path: "visits",
        icon: Hospital,
      },
      {
        label: "Medical records",
        path: "medical-records",
        icon: FileText,
      },
      {
        label: "Prescriptions",
        path: "prescriptions",
        icon: Pill,
      },
      {
        label: "Lab reports",
        path: "lab-reports",
        icon: FlaskConical,
      },
      {
        label: "Allergies",
        path: "allergies",
        icon: ShieldAlert,
      },
    ],
  },
  {
    title: "Care continuity",
    items: [
      {
        label: "Appointments",
        path: "appointments",
        icon: CalendarDays,
      },
      {
        label: "Referrals",
        path: "referrals",
        icon: ArrowRightLeft,
      },
      {
        label: "Follow-ups",
        path: "follow-ups",
        icon: CalendarClock,
      },
    ],
  },
  {
    title: "Health monitoring",
    items: [
      {
        label: "Vital signs",
        path: "vital-signs",
        icon: Activity,
      },
      {
        label: "Health trends",
        path: "health-trends",
        icon: ChartNoAxesCombined,
      },
      {
        label: "Access history",
        path: "access-history",
        icon: History,
      },
    ],
  },
]

interface PatientSidebarProps {
  onClose?: () => void
  onLogout: () => void
  loggingOut: boolean
}

export function PatientSidebar({
  onClose,
  onLogout,
  loggingOut,
}: PatientSidebarProps) {
  return (
    <aside className="flex h-full w-64 flex-col bg-slate-950 text-slate-300">
      <div className="flex items-center gap-3 border-b border-slate-800 p-5">
        <div className="rounded-xl bg-teal-600 p-2.5">
          <HeartPulse className="size-6 text-white" />
        </div>

        <div className="flex-1">
          <h1 className="font-bold text-white">
            MRC System
          </h1>

          <p className="text-xs text-slate-400">
            Patient portal
          </p>
        </div>

        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation"
            className="rounded-lg p-1 hover:bg-slate-800"
          >
            <X className="size-5" />
          </button>
        )}
      </div>

      <nav
        aria-label="Patient navigation"
        className="flex-1 space-y-5 overflow-y-auto px-3 py-5"
      >
        {navigationGroups.map((group) => (
          <div key={group.title}>
            <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              {group.title}
            </p>

            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon

                return (
                  <NavLink
                    key={item.path}
                    to={`/patient/${item.path}`}
                    onClick={onClose}
                    className={({ isActive }) =>
                      [
                        "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                        isActive
                          ? "bg-teal-600 text-white"
                          : "hover:bg-slate-800 hover:text-white",
                      ].join(" ")
                    }
                  >
                    <Icon className="size-4 shrink-0" />
                    {item.label}
                  </NavLink>
                )
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-slate-800 p-4">
        <div className="mb-4 flex items-center gap-2 text-xs text-slate-400">
          <ClipboardList className="size-4" />
          Academic demonstration
        </div>

        <button
          type="button"
          disabled={loggingOut}
          onClick={onLogout}
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm hover:bg-slate-800 hover:text-white disabled:opacity-50"
        >
          <LogOut className="size-4" />

          {loggingOut ? "Signing out..." : "Sign out"}
        </button>
      </div>
    </aside>
  )
}
