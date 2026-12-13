
import {
  UserRound,
  Clock,
  ShieldCheck,
  ArrowRight,
} from "lucide-react"

import { Link } from "react-router-dom"

import type {
  DoctorActivePatient,
} from "@/types/doctor"

import {
  useAccessCountdown,
} from "@/hooks/use-access-countdown"

import {
  formatDateTime,
} from "@/utils/formatters"

interface ActivePatientCardProps {
  patient: DoctorActivePatient
  onRevoke?: (grantId: number) => void
  revoking?: boolean
}

export function ActivePatientCard({
  patient,
  onRevoke,
  revoking = false,
}: ActivePatientCardProps) {
  const countdown = useAccessCountdown(
    patient.expires_at,
  )

  return (
    <article className="rounded-xl border bg-white p-5 shadow-sm">

      <div className="flex flex-wrap items-start justify-between gap-3">

        <div className="flex items-center gap-3">
          <div className="rounded-full bg-teal-50 p-3">
            <UserRound className="size-6 text-teal-700" />
          </div>

          <div>
            <h3 className="font-semibold">
              {patient.patient_name}
            </h3>

            <p className="text-xs text-slate-500">
              {patient.patient_code}
            </p>
          </div>
        </div>

        <div
          className={[
            "flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold tabular-nums",
            countdown.isExpired
              ? "bg-red-50 text-red-700"
              : countdown.isExpiringSoon
                ? "bg-amber-50 text-amber-700"
                : "bg-teal-50 text-teal-700",
          ].join(" ")}
        >
          <Clock className="size-4" />

          {countdown.isExpired
            ? "Expired"
            : countdown.formattedTime}
        </div>
      </div>

      <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-2">

        <div>
          <dt className="text-xs text-slate-500">
            Verification method
          </dt>

          <dd className="mt-1 flex items-center gap-1.5 font-medium">
            <ShieldCheck className="size-4 text-teal-700" />

            {patient.verification_method === "dob"
              ? "Date of birth"
              : "One-time password"}
          </dd>
        </div>

        <div>
          <dt className="text-xs text-slate-500">
            Access granted
          </dt>

          <dd className="mt-1">
            {formatDateTime(patient.granted_at)}
          </dd>
        </div>

        <div className="sm:col-span-2">
          <dt className="text-xs text-slate-500">
            Access reason
          </dt>

          <dd className="mt-1 break-words">
            {patient.access_reason}
          </dd>
        </div>
      </dl>

      <div className="mt-5 flex flex-wrap items-center gap-3 border-t pt-4">

        {!countdown.isExpired && (
          <Link
            to={`/doctor/workspace/${patient.grant_id}`}
            className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800"
          >
            Open workspace
            <ArrowRight className="size-4" />
          </Link>
        )}
        {!countdown.isExpired && (
  <Link
    to={`/doctor/consultations/${patient.grant_id}`}
    className="inline-flex items-center gap-2 rounded-lg border border-teal-200 px-4 py-2 text-sm font-medium text-teal-700 hover:bg-teal-50"
  >
    Consultations
    <ArrowRight className="size-4" />
  </Link>
)}

        {onRevoke && !countdown.isExpired && (
          <button
            type="button"
            disabled={revoking}
            onClick={() =>
              onRevoke(patient.grant_id)
            }
            className="rounded-lg border border-red-200 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
          >
            {revoking
              ? "Revoking..."
              : "Revoke access"}
          </button>
        )}
      </div>
    </article>
  )
}
