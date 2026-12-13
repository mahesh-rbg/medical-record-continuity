import { Link } from "react-router-dom"

import {
  ArrowLeft,
  Stethoscope,
  RefreshCw,
} from "lucide-react"

import type {
  ClinicalVisitResponse,
} from "@/types/clinical"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"


interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  onRefresh: () => void
}


export function ConsultationHeader({
  grantId,
  visit,
  onRefresh,
}: Props) {

  const statusClass =
    visit.status === "completed"
      ? "bg-green-500/10 text-green-600"
      : visit.status === "cancelled"
        ? "bg-red-500/10 text-red-600"
        : "bg-amber-500/10 text-amber-600"

  return (
    <section className="space-y-4 rounded-xl border bg-card p-5">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <Link
          to={`/doctor/consultations/${grantId}`}
          className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          All consultations
        </Link>

        <button
          type="button"
          onClick={onRefresh}
          className="flex items-center gap-2 rounded-lg border px-3 py-2 text-sm"
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>

      </div>

      <div className="flex flex-wrap items-start justify-between gap-4">

        <div className="flex items-start gap-3">

          <div className="rounded-xl bg-primary/10 p-3">
            <Stethoscope className="size-6 text-primary" />
          </div>

          <div>

            <h1 className="text-xl font-semibold">
              {visit.patient_name}
            </h1>

            <p className="text-sm text-muted-foreground">
              {visit.patient_code}
              {" · "}
              {visit.visit_code}
            </p>

            <p className="mt-1 text-sm">
              {visit.hospital_name}
            </p>

            <p className="text-sm text-muted-foreground">
              {visit.doctor_name}
            </p>

          </div>

        </div>

        <span
          className={
            `rounded-full px-3 py-1 text-xs font-medium ${statusClass}`
          }
        >
          {formatLabel(visit.status)}
        </span>

      </div>

      <div className="grid gap-3 border-t pt-4 sm:grid-cols-2">

        <div>

          <p className="text-xs text-muted-foreground">
            Visit type
          </p>

          <p className="text-sm font-medium">
            {formatLabel(visit.visit_type)}
          </p>

        </div>

        <div>

          <p className="text-xs text-muted-foreground">
            Consultation date
          </p>

          <p className="text-sm font-medium">
            {formatDateTime(visit.visit_date)}
          </p>

        </div>

        <div className="sm:col-span-2">

          <p className="text-xs text-muted-foreground">
            Chief complaint
          </p>

          <p className="whitespace-pre-wrap text-sm">
            {visit.chief_complaint}
          </p>

        </div>

      </div>

    </section>
  )
}