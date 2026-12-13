import {
  useEffect,
  useState,
  type ReactNode,
} from "react"

import { Link } from "react-router-dom"

import { doctorApi } from "@/api/doctor"
import { getApiError } from "@/api/client"

import { useDoctor } from "@/context/doctor-context"

import { useAccessCountdown } from "@/hooks/use-access-countdown"

import type {
  DoctorActivePatient,
} from "@/types/doctor"


interface Props {
  grantId: number
  children: (grant: DoctorActivePatient) => ReactNode
}


interface AccessState {
  grant: DoctorActivePatient | null
  loading: boolean
  error: string | null
}


export function ConsultationAccessGuard({
  grantId,
  children,
}: Props) {

  const { hospitalId } = useDoctor()

  if (
    !Number.isSafeInteger(grantId) ||
    grantId <= 0
  ) {
    return (
      <AccessNotice message="Invalid patient access grant." />
    )
  }

  if (hospitalId === null) {
    return (
      <AccessNotice message="Select an authorized hospital first." />
    )
  }

  return (
    <VerifiedConsultationAccess
      key={`${hospitalId}:${grantId}`}
      hospitalId={hospitalId}
      grantId={grantId}
    >
      {children}
    </VerifiedConsultationAccess>
  )
}


function VerifiedConsultationAccess({
  hospitalId,
  grantId,
  children,
}: Props & {
  hospitalId: number
}) {

  const [state, setState] = useState<AccessState>({
    grant: null,
    loading: true,
    error: null,
  })

  const [revision, setRevision] = useState(0)

  const countdown = useAccessCountdown(
    state.grant?.expires_at ?? null,
  )

  useEffect(() => {

    const controller = new AbortController()

    let checking = false

    async function validateAccess() {

      if (
        checking ||
        controller.signal.aborted
      ) {
        return
      }

      checking = true

      try {

        const grants =
          await doctorApi.getActivePatients(
            hospitalId,
            controller.signal,
          )

        if (controller.signal.aborted) return

        const grant = grants.find(
          (item) =>
            item.grant_id === grantId &&
            item.hospital_id === hospitalId &&
            item.remaining_seconds > 0,
        )

        if (!grant) {

          setState({
            grant: null,
            loading: false,
            error:
              "Patient access has expired, been revoked, " +
              "or belongs to another hospital.",
          })

          return
        }

        setState({
          grant,
          loading: false,
          error: null,
        })

      } catch (error) {

        if (controller.signal.aborted) return

        setState({
          grant: null,
          loading: false,
          error: getApiError(error),
        })

      } finally {
        checking = false
      }
    }

    function handleVisibility() {

      if (
        document.visibilityState === "visible"
      ) {
        void validateAccess()
      }
    }

    void validateAccess()

    const interval = window.setInterval(
      () => void validateAccess(),
      15000,
    )

    window.addEventListener(
      "focus",
      validateAccess,
    )

    document.addEventListener(
      "visibilitychange",
      handleVisibility,
    )

    return () => {

      controller.abort()

      window.clearInterval(interval)

      window.removeEventListener(
        "focus",
        validateAccess,
      )

      document.removeEventListener(
        "visibilitychange",
        handleVisibility,
      )
    }

  }, [hospitalId, grantId, revision])


  if (state.loading) {

    return (
      <div
        role="status"
        className="rounded-xl border bg-card p-6"
      >
        Verifying patient access...
      </div>
    )
  }

  if (
    state.error ||
    !state.grant ||
    countdown.isExpired
  ) {

    return (
      <AccessNotice
        message={
          state.error ??
          "Patient access has expired."
        }
        onRetry={() => {

          setState({
            grant: null,
            loading: true,
            error: null,
          })

          setRevision(
            (previous) => previous + 1,
          )
        }}
      />
    )
  }

  return (
    <div className="space-y-4">

      <div
        className={
          countdown.isExpiringSoon
            ? "rounded-xl border border-amber-500 bg-amber-500/10 p-4"
            : "rounded-xl border bg-card p-4"
        }
      >

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div>

            <p className="font-semibold">
              Verified patient access
            </p>

            <p className="text-sm text-muted-foreground">
              {state.grant.patient_name}
              {" · "}
              {state.grant.patient_code}
            </p>

          </div>

          <div className="text-right">

            <p className="text-xs text-muted-foreground">
              Access remaining
            </p>

            <p className="font-mono text-xl font-semibold">
              {countdown.formattedTime}
            </p>

          </div>

        </div>

        {countdown.isExpiringSoon && (
          <p className="mt-3 text-sm text-amber-600">
            Patient access expires soon.
            Save your clinical work.
          </p>
        )}

      </div>

      {children(state.grant)}

    </div>
  )
}


function AccessNotice({
  message,
  onRetry,
}: {
  message: string
  onRetry?: () => void
}) {

  return (
    <div
      role="alert"
      className="space-y-4 rounded-xl border bg-card p-6"
    >

      <h2 className="text-lg font-semibold">
        Consultation unavailable
      </h2>

      <p className="text-sm text-muted-foreground">
        {message}
      </p>

      <div className="flex flex-wrap gap-3">

        <Link
          to="/doctor/active-patients"
          className="rounded-lg border px-4 py-2 text-sm"
        >
          Active patients
        </Link>

        <Link
          to="/doctor/verify-patient"
          className="rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground"
        >
          Verify patient
        </Link>

        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="rounded-lg border px-4 py-2 text-sm"
          >
            Retry verification
          </button>
        )}

      </div>

    </div>
  )
}