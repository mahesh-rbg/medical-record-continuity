
import {
  HeartPulse,
  LayoutDashboard,
  UserRound,
  UserRoundPlus,
  ShieldCheck,
  Users,
  ClipboardList,
  LogOut,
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
    title: "Patient management",
    items: [
      {
        label: "Register patient",
        path: "register-patient",
        icon: UserRoundPlus,
      },
      {
        label: "Verify patient",
        path: "verify-patient",
        icon: ShieldCheck,
      },
      {
        label: "Active patients",
        path: "active-patients",
        icon: Users,
      },
    ],
  },
]

interface DoctorSidebarProps {
  onClose?: () => void
  onLogout: () => void
  loggingOut: boolean
}

export function DoctorSidebar({
  onClose,
  onLogout,
  loggingOut,
}: DoctorSidebarProps) {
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
            Doctor portal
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
        aria-label="Doctor navigation"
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
                    to={`/doctor/${item.path}`}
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

        <div className="rounded-lg border border-slate-800 p-3">
          <p className="text-xs font-semibold text-slate-300">
            Clinical modules
          </p>

          <p className="mt-2 text-xs leading-relaxed text-slate-500">
            Visit creation, clinical record management,
            referrals and follow-up management will be
            enabled in the upcoming implementation phases.
          </p>
        </div>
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

          {loggingOut
            ? "Signing out..."
            : "Sign out"}
        </button>
      </div>
    </aside>
  )
}
