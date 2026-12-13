
import {
  ArrowRight,
  Hospital,
  CalendarDays,
  UserRound,
} from "lucide-react"

import { Link } from "react-router-dom"

import type { RecentVisit } from "@/types/patient"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import { StatusBadge } from "@/components/shared/StatusBadge"
import { EmptyState } from "@/components/shared/EmptyState"

export function RecentVisits({
  visits,
}: {
  visits: RecentVisit[]
}) {
  return (
    <section className="rounded-xl border bg-white p-5 shadow-sm">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">
            Recent hospital visits
          </h2>

          <p className="text-sm text-slate-500">
            Your medical journey across healthcare providers.
          </p>
        </div>

        <Link
          to="/patient/visits"
          className="inline-flex items-center gap-2 text-sm font-medium text-teal-700 hover:underline"
        >
          View all visits
          <ArrowRight className="size-4" />
        </Link>
      </div>

      {visits.length === 0 ? (
        <EmptyState
          title="No hospital visits"
          message="Your hospital visit history will appear here."
        />
      ) : (
        <div className="space-y-4">
          {visits.map((visit) => (
            <article
              key={visit.visit_code}
              className="flex gap-4 rounded-xl border border-slate-100 p-4"
            >
              <div className="hidden h-fit rounded-xl bg-teal-50 p-3 sm:block">
                <Hospital className="size-5 text-teal-700" />
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-semibold text-slate-900">
                    {visit.hospital_name}
                  </h3>

                  <StatusBadge status={visit.status} />
                </div>

                <div className="mt-2 flex flex-wrap gap-x-4 gap-y-2 text-sm text-slate-500">
                  <span className="inline-flex items-center gap-1.5">
                    <UserRound className="size-4" />
                    {visit.doctor_name}
                  </span>

                  <span className="inline-flex items-center gap-1.5">
                    <CalendarDays className="size-4" />
                    {formatDateTime(visit.visit_date)}
                  </span>
                </div>

                <p className="mt-3 text-sm text-slate-700">
                  {visit.chief_complaint}
                </p>

                <p className="mt-2 text-xs text-slate-500">
                  {visit.visit_code}
                  {" · "}
                  {formatLabel(visit.visit_type)}
                </p>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
