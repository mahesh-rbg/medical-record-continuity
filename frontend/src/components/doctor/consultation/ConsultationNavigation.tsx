import { NavLink } from "react-router-dom"

import {
  ClipboardList,
  HeartPulse,
  FileText,
  Pill,
  FlaskConical,
  History,
  CheckCircle,
} from "lucide-react"


const sections = [
  {
    path: "",
    label: "Visit details",
    icon: ClipboardList,
  },
  {
    path: "vitals",
    label: "Vital signs",
    icon: HeartPulse,
  },
  {
    path: "medical-record",
    label: "Medical record",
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
    icon: History,
  },
  {
    path: "versions",
    label: "Version history",
    icon: History,
  },
  {
    path: "referrals",
    label: "Referrals",
    icon: ClipboardList,
  },
  {
    path: "follow-ups",
    label: "Follow-ups",
    icon: History,
  },
  {
    path: "completion",
    label: "Completion",
    icon: CheckCircle,
  },
]


export function ConsultationNavigation({
  grantId,
  visitCode,
}: {
  grantId: number
  visitCode: string
}) {

  const base =
    `/doctor/consultations/${grantId}` +
    `/${encodeURIComponent(visitCode)}`

  return (
    <nav
      aria-label="Consultation sections"
      className="flex flex-wrap gap-2 rounded-xl border bg-card p-3"
    >

      {sections.map((section) => {

        const Icon = section.icon

        const destination = section.path
          ? `${base}/${section.path}`
          : base

        return (
          <NavLink
            key={section.path}
            to={destination}
            end
            className={({ isActive }) =>
              [
                "flex items-center gap-2 rounded-lg",
                "px-3 py-2 text-sm font-medium",
                "transition-colors",
                isActive
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-muted",
              ].join(" ")
            }
          >

            <Icon className="size-4" />

            {section.label}

          </NavLink>
        )
      })}

    </nav>
  )
}