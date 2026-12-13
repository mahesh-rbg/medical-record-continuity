
import {
  useRef,
  useState,
} from "react"

import type { FormEvent } from "react"

import {
  ShieldCheck,
  CalendarDays,
  KeyRound,
  LoaderCircle,
  Clock,
  CheckCircle2,
  ArrowRight,
  LockKeyhole,
} from "lucide-react"

import { Link } from "react-router-dom"

import { patientAccessApi } from "@/api/auth"
import { getApiError } from "@/api/client"

import { useDoctor } from "@/context/doctor-context"

import {
  RequireHospital,
} from "@/components/doctor/RequireHospital"

import {
  FormField,
} from "@/components/doctor/FormField"

import {
  formStyles,
} from "@/components/doctor/form-styles"

import {
  useAccessCountdown,
} from "@/hooks/use-access-countdown"

import type {
  OTPChallenge,
  PatientAccessGrant,
  VerificationMethod,
} from "@/types/auth"


interface PendingChallenge {
  challenge: OTPChallenge
  hospitalId: number
  accessReason: string
  resendAt: string
}


function VerificationContent({
  hospitalId,
}: {
  hospitalId: number
}) {
  const { selectedHospital } = useDoctor()

  const [method, setMethod] =
    useState<VerificationMethod>("dob")

  const [aadhaar, setAadhaar] =
    useState("")

  const [dateOfBirth, setDateOfBirth] =
    useState("")

  const [accessReason, setAccessReason] =
    useState("")

  const [otp, setOtp] =
    useState("")

  const [pending, setPending] =
    useState<PendingChallenge | null>(null)

  const [grant, setGrant] =
    useState<PatientAccessGrant | null>(null)

  const [busy, setBusy] =
    useState(false)

  const [error, setError] =
    useState<string | null>(null)

  const [confirmed, setConfirmed] =
    useState(false)

  const requestInProgress = useRef(false)

  const challengeCountdown =
    useAccessCountdown(
      pending?.challenge.expires_at ?? null,
    )

  const resendCountdown =
    useAccessCountdown(
      pending?.resendAt ?? null,
    )

  const grantCountdown =
    useAccessCountdown(
      grant?.expires_at ?? null,
    )

  function changeMethod(
    nextMethod: VerificationMethod,
  ) {
    if (busy) return

    setMethod(nextMethod)
    setDateOfBirth("")
    setOtp("")
    setPending(null)
    setError(null)
    setConfirmed(false)
  }

  function resetVerification() {
    if (busy) return

    setAadhaar("")
    setDateOfBirth("")
    setAccessReason("")
    setOtp("")
    setPending(null)
    setGrant(null)
    setError(null)
    setConfirmed(false)
  }

  function validateContext() {
    if (!/^0000\d{8}$/.test(aadhaar)) {
      setError(
        "Enter a fictional 12-digit Aadhaar number beginning with 0000.",
      )
      return false
    }

    if (
      accessReason.trim().length < 5 ||
      accessReason.trim().length > 500
    ) {
      setError(
        "Enter an access reason containing 5 to 500 characters.",
      )
      return false
    }

    if (!confirmed) {
      setError(
        "Confirm the academic verification requirement.",
      )
      return false
    }

    return true
  }

  function acceptGrant(
    response: PatientAccessGrant,
  ) {
    setGrant(response)
    setAadhaar("")
    setDateOfBirth("")
    setOtp("")
    setPending(null)
    setConfirmed(false)
  }

  async function execute(
    operation: () => Promise<void>,
  ) {
    if (requestInProgress.current) return

    requestInProgress.current = true
    setBusy(true)
    setError(null)

    try {
      await operation()
    } catch (error) {
      setError(getApiError(error))
    } finally {
      requestInProgress.current = false
      setBusy(false)
    }
  }

  async function requestOTP() {
    if (!validateContext()) return

    await execute(async () => {
      const reason = accessReason.trim()

      const challenge =
        await patientAccessApi.requestOTP({
          dummy_aadhaar: aadhaar,
          hospital_id: hospitalId,
          access_reason: reason,
        })

      setPending({
        challenge,
        hospitalId,
        accessReason: reason,
        resendAt: new Date(
          Date.now() +
          challenge.resend_after_seconds * 1000,
        ).toISOString(),
      })

      setOtp("")
    })
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (busy) return

    setError(null)

    if (method === "dob") {
      if (!validateContext()) return

      if (!dateOfBirth) {
        setError("Enter the patient's date of birth.")
        return
      }

      await execute(async () => {
        const response =
          await patientAccessApi.verifyDOB({
            dummy_aadhaar: aadhaar,
            date_of_birth: dateOfBirth,
            hospital_id: hospitalId,
            access_reason: accessReason.trim(),
          })

        acceptGrant(response)
      })

      return
    }

    if (!pending) {
      await requestOTP()
      return
    }

    if (challengeCountdown.isExpired) {
      setError(
        "The OTP has expired. Request a new OTP.",
      )
      return
    }

    if (!/^\d{6}$/.test(otp)) {
      setError("Enter the six-digit OTP.")
      return
    }

    await execute(async () => {
      const response =
        await patientAccessApi.verifyOTP({
          challenge_id:
            pending.challenge.challenge_id,
          otp,
          hospital_id: pending.hospitalId,
          access_reason: pending.accessReason,
        })

      acceptGrant(response)
    })
  }

  if (grant) {
    return (
      <section className={formStyles.card}>

        <div className="mx-auto max-w-xl text-center">

          <CheckCircle2 className="mx-auto mb-4 size-14 text-teal-600" />

          <h2 className="text-xl font-bold">
            Patient verified successfully
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            {grant.message}
          </p>

          <div className="mt-6 rounded-xl bg-slate-50 p-5">

            <h3 className="text-lg font-semibold">
              {grant.patient.full_name}
            </h3>

            <p className="mt-1 text-sm text-slate-500">
              {grant.patient.patient_code}
            </p>

            <div className="mt-5 flex items-center justify-center gap-2">

              <Clock className="size-5 text-teal-700" />

              <span className="text-3xl font-bold tabular-nums">
                {grantCountdown.formattedTime}
              </span>
            </div>

            <p className="mt-2 text-xs text-slate-500">
              {grantCountdown.isExpired
                ? "Access expired"
                : "Remaining temporary access"}
            </p>
          </div>

          <div className="mt-5 space-y-3 text-left text-sm">

            <div>
              <p className="text-xs text-slate-500">
                Authorized hospital
              </p>

              <p className="mt-1 font-medium">
                {selectedHospital?.hospital_name}
              </p>
            </div>

            <div>
              <p className="text-xs text-slate-500">
                Verification method
              </p>

              <p className="mt-1 font-medium">
                {grant.verification_method === "dob"
                  ? "Date of birth"
                  : "One-time password"}
              </p>
            </div>

            <div>
              <p className="text-xs text-slate-500">
                Access reason
              </p>

              <p className="mt-1 break-words">
                {grant.access_reason}
              </p>
            </div>
          </div>

          <div className={`mt-5 text-left ${formStyles.success}`}>
            <div className="flex items-start gap-2">
              <LockKeyhole className="mt-0.5 size-4 shrink-0" />

              <span>
                Access is temporary, session-bound,
                hospital-bound and read-only.
              </span>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap justify-center gap-3">

            {!grantCountdown.isExpired && (
              <Link
                to={`/doctor/workspace/${grant.grant_id}`}
                className={formStyles.primaryButton}
              >
                Open patient workspace
                <ArrowRight className="size-4" />
              </Link>
            )}

            <button
              type="button"
              onClick={resetVerification}
              className={formStyles.secondaryButton}
            >
              Verify another patient
            </button>

            <Link
              to="/doctor/active-patients"
              className={formStyles.secondaryButton}
            >
              Manage access
            </Link>
          </div>
        </div>
      </section>
    )
  }

  return (
    <div className="mx-auto max-w-3xl space-y-5">

      <div className={formStyles.notice}>
        Use fictional patient identities only.
        Verification is required before viewing
        cross-hospital medical history.
      </div>

      <section className={formStyles.card}>

        <h2 className="font-semibold">
          Select verification method
        </h2>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">

          <button
            type="button"
            disabled={busy}
            aria-pressed={method === "dob"}
            onClick={() => changeMethod("dob")}
            className={[
              "rounded-xl border p-4 text-left transition-colors",
              method === "dob"
                ? "border-teal-600 bg-teal-50"
                : "hover:bg-slate-50",
            ].join(" ")}
          >
            <CalendarDays className="mb-3 size-6 text-teal-700" />

            <p className="font-semibold">
              Date of birth
            </p>

            <p className="mt-1 text-xs text-slate-500">
              Verify a fictional Aadhaar number
              and date of birth.
            </p>
          </button>

          <button
            type="button"
            disabled={busy}
            aria-pressed={method === "otp"}
            onClick={() => changeMethod("otp")}
            className={[
              "rounded-xl border p-4 text-left transition-colors",
              method === "otp"
                ? "border-teal-600 bg-teal-50"
                : "hover:bg-slate-50",
            ].join(" ")}
          >
            <KeyRound className="mb-3 size-6 text-teal-700" />

            <p className="font-semibold">
              One-time password
            </p>

            <p className="mt-1 text-xs text-slate-500">
              Verify using a simulated OTP challenge.
            </p>
          </button>
        </div>
      </section>

      <form
        onSubmit={handleSubmit}
        autoComplete="off"
        className={`${formStyles.card} space-y-5`}
      >

        {error && (
          <div
            role="alert"
            className={formStyles.error}
          >
            {error}
          </div>
        )}

        <fieldset
          disabled={busy || pending !== null}
          className="space-y-5"
        >

          <FormField
            label="Fictional Aadhaar number"
            htmlFor="verify_aadhaar"
            required
          >
            <input
              id="verify_aadhaar"
              required
              inputMode="numeric"
              pattern="0000[0-9]{8}"
              maxLength={12}
              placeholder="000000000001"
              value={aadhaar}
              onChange={(event) =>
                setAadhaar(
                  event.target.value
                    .replace(/\D/g, "")
                    .slice(0, 12),
                )
              }
              className={formStyles.input}
            />
          </FormField>

          {method === "dob" && (
            <FormField
              label="Patient date of birth"
              htmlFor="verify_dob"
              required
            >
              <input
                id="verify_dob"
                type="date"
                required
                value={dateOfBirth}
                onChange={(event) =>
                  setDateOfBirth(event.target.value)
                }
                className={formStyles.input}
              />
            </FormField>
          )}

          <FormField
            label="Reason for accessing medical history"
            htmlFor="access_reason"
            required
            hint="5 to 500 characters. This reason is recorded in the audit log."
          >
            <textarea
              id="access_reason"
              required
              rows={4}
              minLength={5}
              maxLength={500}
              placeholder="Review previous treatment and referral history."
              value={accessReason}
              onChange={(event) =>
                setAccessReason(event.target.value)
              }
              className={formStyles.input}
            />

            <p className="mt-1 text-right text-xs text-slate-500">
              {accessReason.length}/500
            </p>
          </FormField>

          <label className="flex items-start gap-3 text-sm">

            <input
              type="checkbox"
              required
              checked={confirmed}
              onChange={(event) =>
                setConfirmed(event.target.checked)
              }
              className="mt-1 size-4 accent-teal-700"
            />

            <span>
              I confirm that this verification is
              for a legitimate fictional clinical
              consultation in the academic system.
            </span>
          </label>
        </fieldset>

        {pending && (
          <section className="space-y-4 rounded-xl border bg-slate-50 p-4">

            <div className="flex items-center justify-between gap-3">

              <h3 className="font-semibold">
                OTP verification
              </h3>

              <span className="flex items-center gap-1.5 text-sm font-medium tabular-nums">
                <Clock className="size-4" />

                {challengeCountdown.isExpired
                  ? "Expired"
                  : challengeCountdown.formattedTime}
              </span>
            </div>

            <p className="text-xs text-slate-500">
              {pending.challenge.message}
              {" "}For local demonstration, check
              the backend terminal for the simulated OTP.
            </p>

            <FormField
              label="Six-digit OTP"
              htmlFor="patient_otp"
              required
            >
              <input
                id="patient_otp"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="[0-9]{6}"
                maxLength={6}
                required
                disabled={
                  busy ||
                  challengeCountdown.isExpired
                }
                value={otp}
                onChange={(event) =>
                  setOtp(
                    event.target.value
                      .replace(/\D/g, "")
                      .slice(0, 6),
                  )
                }
                className={`${formStyles.input} text-center text-xl tracking-widest`}
              />
            </FormField>

            <div className="flex flex-wrap items-center gap-3">

              <button
                type="button"
                disabled={
                  busy ||
                  !resendCountdown.isExpired
                }
                onClick={requestOTP}
                className={formStyles.secondaryButton}
              >
                {resendCountdown.isExpired
                  ? "Resend OTP"
                  : `Resend in ${resendCountdown.formattedTime}`}
              </button>

              <button
                type="button"
                disabled={busy}
                onClick={() => {
                  setPending(null)
                  setOtp("")
                  setError(null)
                }}
                className="text-sm font-medium text-teal-700 hover:underline"
              >
                Change verification details
              </button>
            </div>
          </section>
        )}

        <div className="flex flex-wrap gap-3 border-t pt-5">

          <button
            type="submit"
            disabled={
              busy ||
              !confirmed ||
              (
                pending !== null &&
                challengeCountdown.isExpired
              )
            }
            className={formStyles.primaryButton}
          >
            {busy ? (
              <LoaderCircle className="size-4 animate-spin" />
            ) : (
              <ShieldCheck className="size-4" />
            )}

            {busy
              ? "Processing..."
              : method === "dob"
                ? "Verify patient"
                : pending
                  ? "Verify OTP"
                  : "Request OTP"}
          </button>

          <button
            type="button"
            disabled={busy}
            onClick={resetVerification}
            className={formStyles.secondaryButton}
          >
            Clear
          </button>
        </div>
      </form>

      <p className="text-center text-xs text-slate-500">
        Patient not registered?{" "}

        <Link
          to="/doctor/register-patient"
          className="font-medium text-teal-700 hover:underline"
        >
          Register a new patient
        </Link>
      </p>
    </div>
  )
}


export default function VerifyPatient() {
  const { hospitalId } = useDoctor()

  return (
    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          Verify patient
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Establish temporary authorization to view
          a patient's medical history.
        </p>
      </div>

      <RequireHospital>
        {hospitalId !== null && (
          <VerificationContent
            key={hospitalId}
            hospitalId={hospitalId}
          />
        )}
      </RequireHospital>
    </div>
  )
}
