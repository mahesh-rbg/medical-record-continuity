
import {
  ArrowLeft,
  UserRound,
  Hospital,
  ShieldCheck,
  Clock,
  LockKeyhole,
  RefreshCw,
} from "lucide-react"

import { Link } from "react-router-dom"

import type { PatientWorkspace } from "@/types/doctor"

import { formatDateTime } from "@/utils/formatters"

import { useAccessCountdown } from "@/hooks/use-access-countdown"

import { formStyles } from "./form-styles"

interface WorkspaceHeaderProps {
  workspace: PatientWorkspace
  onRefresh: () => void
}

export function WorkspaceHeader({
  workspace,
  onRefresh,
}: WorkspaceHeaderProps) {
  const { patient, access } = workspace

  const countdown = useAccessCountdown(
    access.expires_at,
  )

  return (
    <div className="space-y-4">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <Link
          to="/doctor/active-patients"
          className="inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-teal-700"
        >
          <ArrowLeft className="size-4" />
          Back to active patients
        </Link>
        {!countdown.isExpired && (
  <Link
    to={`/doctor/consultations/${access.grant_id}`}
    className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800"
  >
    Manage consultations
  </Link>
)}

        <button
          type="button"
          onClick={onRefresh}
          className={formStyles.secondaryButton}
        >
          <RefreshCw className="size-4" />
          Refresh workspace
        </button>

      </div>

      <section className={formStyles.card}>

        <div className="flex flex-wrap items-start justify-between gap-5">

          <div className="flex min-w-0 items-start gap-4">

            <div className="flex size-16 shrink-0 items-center justify-center rounded-full bg-teal-50">
              <UserRound className="size-8 text-teal-700" />
            </div>

            <div className="min-w-0">

              <h1 className="break-words text-2xl font-bold">
                {patient.full_name}
              </h1>

              <p className="mt-1 text-sm text-slate-500">
                {patient.patient_code}
              </p>

              <div className="mt-3 flex flex-wrap gap-2">

                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium">
                  Age: {patient.age}
                </span>

                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium">
                  Blood group: {patient.blood_group ?? "Not recorded"}
                </span>

                <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-3 py-1 text-xs font-medium text-teal-700">
                  <ShieldCheck className="size-3.5" />
                  Verified patient
                </span>

              </div>
            </div>
          </div>

          <div
            className={[
              "min-w-40 rounded-xl border p-4 text-center",
              countdown.isExpiringSoon
                ? "border-amber-200 bg-amber-50 text-amber-800"
                : "border-teal-200 bg-teal-50 text-teal-800",
            ].join(" ")}
          >
            <div className="flex items-center justify-center gap-2 text-xs font-medium">
              <Clock className="size-4" />
              Access remaining
            </div>

            <p className="mt-2 text-3xl font-bold tabular-nums">
              {countdown.formattedTime}
            </p>

            <p className="mt-1 text-xs">
              {countdown.isExpired
                ? "Access expired"
                : "Temporary authorization"}
            </p>
          </div>
        </div>

        <div className="mt-6 grid gap-4 border-t pt-5 sm:grid-cols-2 xl:grid-cols-3">

          <div>
            <p className="flex items-center gap-2 text-xs text-slate-500">
              <Hospital className="size-4" />
              Authorized hospital
            </p>

            <p className="mt-2 text-sm font-medium">
              {access.hospital_name}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">
              Authorized doctor
            </p>

            <p className="mt-2 text-sm font-medium">
              {access.doctor_name}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">
              Verification method
            </p>

            <p className="mt-2 text-sm font-medium">
              {access.verification_method === "dob"
                ? "Date of birth"
                : "One-time password"}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">
              Access granted at
            </p>

            <p className="mt-2 text-sm font-medium">
              {formatDateTime(access.granted_at)}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">
              Access expires at
            </p>

            <p className="mt-2 text-sm font-medium">
              {formatDateTime(access.expires_at)}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">
              Access mode
            </p>

            <p className="mt-2 flex items-center gap-2 text-sm font-medium">
              <LockKeyhole className="size-4 text-teal-700" />
              Read-only
            </p>
          </div>

        </div>

        <div className="mt-5 rounded-lg bg-slate-50 p-4">

          <p className="text-xs font-medium text-slate-500">
            Reason for accessing medical history
          </p>

          <p className="mt-2 whitespace-pre-wrap break-words text-sm">
            {access.access_reason}
          </p>

        </div>
      </section>

      <div className={formStyles.success}>
        <div className="flex items-start gap-3">

          <ShieldCheck className="mt-0.5 size-5 shrink-0" />

          <p>
            You are viewing authorized cross-hospital
            medical history. Access is temporary,
            session-bound and read-only.
          </p>

        </div>
      </div>

      {countdown.isExpiringSoon &&
        !countdown.isExpired && (
          <div className={formStyles.notice}>
            Patient access will expire shortly.
            Complete your review or verify the
            patient again.
          </div>
        )}

    </div>
  )
}
