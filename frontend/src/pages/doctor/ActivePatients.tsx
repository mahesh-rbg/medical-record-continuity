
import {
  useCallback,
  useState,
} from "react"

import {
  RefreshCw,
  ShieldCheck,
} from "lucide-react"

import { Link } from "react-router-dom"

import { doctorApi } from "@/api/doctor"

import { patientAccessApi } from "@/api/auth"

import { getApiError } from "@/api/client"

import { useDoctor } from "@/context/doctor-context"

import {
  usePatientData,
} from "@/hooks/use-patient-data"

import {
  RequireHospital,
} from "@/components/doctor/RequireHospital"

import {
  ActivePatientCard,
} from "@/components/doctor/ActivePatientCard"

import {
  LoadingState,
} from "@/components/shared/LoadingState"

import {
  ErrorState,
} from "@/components/shared/ErrorState"

import {
  EmptyState,
} from "@/components/shared/EmptyState"


function ActivePatientsContent({
  hospitalId,
}: {
  hospitalId: number
}) {
  const [revokingId, setRevokingId] =
    useState<number | null>(null)

  const [revokingAll, setRevokingAll] =
    useState(false)

  const [actionError, setActionError] =
    useState<string | null>(null)

  const [message, setMessage] =
    useState<string | null>(null)

  const loadPatients = useCallback(
    (signal: AbortSignal) =>
      doctorApi.getActivePatients(
        hospitalId,
        signal,
      ),
    [hospitalId],
  )

  const {
    data,
    loading,
    error,
    reload,
  } = usePatientData(loadPatients)

  const busy =
    revokingAll || revokingId !== null

  async function revokeGrant(grantId: number) {
    if (busy) return

    const confirmed = window.confirm(
      "Revoke temporary access to this patient's medical history?",
    )

    if (!confirmed) return

    setRevokingId(grantId)
    setActionError(null)
    setMessage(null)

    try {
      const result =
        await patientAccessApi.revokeGrant(
          grantId,
        )

      setMessage(result.message)
      reload()
    } catch (error) {
      setActionError(getApiError(error))
    } finally {
      setRevokingId(null)
    }
  }

  async function revokeAll() {
    if (busy) return

    const confirmed = window.confirm(
      "Revoke all patient access grants in this login session, including grants at other hospitals?",
    )

    if (!confirmed) return

    setRevokingAll(true)
    setActionError(null)
    setMessage(null)

    try {
      const result =
        await patientAccessApi.revokeAllGrants()

      setMessage(result.message)
      reload()
    } catch (error) {
      setActionError(getApiError(error))
    } finally {
      setRevokingAll(false)
    }
  }

  return (
    <div className="space-y-5">

      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/doctor/verify-patient"
          className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800"
        >
          <ShieldCheck className="size-4" />
          Verify patient
        </Link>

        <button
          type="button"
          disabled={loading || busy}
          onClick={reload}
          className="inline-flex items-center gap-2 rounded-lg border bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100 disabled:opacity-50"
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>

        <button
          type="button"
          disabled={busy}
          onClick={revokeAll}
          className="rounded-lg border border-red-200 bg-white px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
        >
          {revokingAll
            ? "Revoking all..."
            : "Revoke all session grants"}
        </button>
      </div>

      <p className="text-xs text-slate-500">
        The list shows grants for the selected hospital.
        Revoking all session grants affects every hospital
        in your current login session.
      </p>

      {actionError && (
        <div
          role="alert"
          className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700"
        >
          {actionError}
        </div>
      )}

      {message && (
        <div
          role="status"
          className="rounded-lg border border-teal-200 bg-teal-50 p-4 text-sm text-teal-800"
        >
          {message}
        </div>
      )}

      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message={error}
          onRetry={reload}
        />
      ) : !data?.length ? (
        <EmptyState
          title="No active patients"
          message="Verify a patient to create a temporary access grant."
        />
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {data.map((patient) => (
            <ActivePatientCard
              key={patient.grant_id}
              patient={patient}
              onRevoke={revokeGrant}
              revoking={busy}
            />
          ))}
        </div>
      )}
    </div>
  )
}


export default function ActivePatients() {
  const { hospitalId } = useDoctor()

  return (
    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          Active patients
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Manage temporary access to verified patient medical histories.
        </p>
      </div>

      <RequireHospital>
        {hospitalId !== null && (
          <ActivePatientsContent
            key={hospitalId}
            hospitalId={hospitalId}
          />
        )}
      </RequireHospital>
    </div>
  )
}
