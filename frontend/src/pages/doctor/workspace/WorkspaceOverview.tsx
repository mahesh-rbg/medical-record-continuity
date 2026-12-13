
import {
  Hospital,
  FileText,
  Pill,
  FlaskConical,
  CalendarDays,
  ArrowRightLeft,
  CalendarClock,
  AlertCircle,
  Building2,
} from "lucide-react"

import type { PatientWorkspace } from "@/types/doctor"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import { formStyles } from "@/components/doctor/form-styles"

export function WorkspaceOverview({
  workspace,
}: {
  workspace: PatientWorkspace
}) {
  const counts = workspace.counts

  const statistics = [
    {
      label: "Hospital visits",
      value: counts.hospital_visits,
      icon: Hospital,
    },
    {
      label: "Medical records",
      value: counts.medical_records,
      icon: FileText,
    },
    {
      label: "Prescriptions",
      value: counts.prescriptions,
      icon: Pill,
    },
    {
      label: "Lab reports",
      value: counts.lab_reports,
      icon: FlaskConical,
    },
    {
      label: "Upcoming appointments",
      value: counts.upcoming_appointments,
      icon: CalendarDays,
    },
    {
      label: "Active referrals",
      value: counts.active_referrals,
      icon: ArrowRightLeft,
    },
    {
      label: "Pending follow-ups",
      value: counts.pending_follow_ups,
      icon: CalendarClock,
    },
    {
      label: "Overdue follow-ups",
      value: counts.overdue_follow_ups,
      icon: AlertCircle,
    },
    {
      label: "Hospitals visited",
      value: workspace.hospitals_visited,
      icon: Building2,
    },
  ]

  return (
    <div className="space-y-6">

      <section>
        <h2 className="mb-4 text-lg font-semibold">
          Clinical history overview
        </h2>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

          {statistics.map((item) => {
            const Icon = item.icon

            return (
              <article
                key={item.label}
                className="rounded-xl border bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between gap-3">

                  <p className="text-sm font-medium text-slate-500">
                    {item.label}
                  </p>

                  <div className="rounded-lg bg-teal-50 p-2">
                    <Icon className="size-5 text-teal-700" />
                  </div>
                </div>

                <p className="mt-3 text-3xl font-bold tabular-nums">
                  {item.value}
                </p>
              </article>
            )
          })}
        </div>
      </section>

      {counts.overdue_follow_ups > 0 && (
        <div className={formStyles.notice}>
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 size-5 shrink-0" />

            <div>
              <p className="font-semibold">
                Overdue follow-ups
              </p>

              <p className="mt-1">
                This patient has{" "}
                {counts.overdue_follow_ups} overdue
                follow-up recommendation(s).
                Review the follow-up history.
              </p>
            </div>
          </div>
        </div>
      )}

      <section className={formStyles.card}>

        <h2 className="text-lg font-semibold">
          Recent hospital visits
        </h2>

        <p className="mt-1 text-sm text-slate-500">
          Previous consultations across hospitals.
        </p>

        {workspace.recent_visits.length === 0 ? (
          <p className="mt-5 rounded-lg bg-slate-50 p-6 text-center text-sm text-slate-500">
            No hospital visits have been recorded.
          </p>
        ) : (
          <div className="mt-5 divide-y">

            {workspace.recent_visits.map((visit) => (
              <article
                key={visit.visit_code}
                className="flex items-start gap-4 py-4"
              >
                <div className="rounded-lg bg-teal-50 p-3">
                  <Hospital className="size-5 text-teal-700" />
                </div>

                <div className="min-w-0 flex-1">

                  <h3 className="font-semibold">
                    {visit.hospital_name}
                  </h3>

                  <p className="mt-1 text-sm text-slate-600">
                    {visit.doctor_name}
                  </p>

                  <p className="mt-2 break-words text-sm">
                    {visit.chief_complaint ?? "Not recorded"}
                  </p>

                  <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500">
                    <span>
                      {formatDateTime(visit.visit_date)}
                    </span>

                    <span>
                      {formatLabel(visit.visit_type)}
                    </span>

                    <span>
                      {formatLabel(visit.status)}
                    </span>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

    </div>
  )
}
