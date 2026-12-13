import {
  useCallback,
  useEffect,
  useState,
} from "react"

import { Link } from "react-router-dom"

import {
  CheckCircle2,
  ClipboardCheck,
  LockKeyhole,
} from "lucide-react"

import { clinicalApi } from "@/api/clinical"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  useClinicalMutation,
} from "@/hooks/use-clinical-mutation"

import type {
  ClinicalVisitResponse,
} from "@/types/clinical"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import {
  getConsultationReadiness,
} from "./consultation-readiness"

import {
  ConsultationReadinessSummary,
} from "./ConsultationReadinessSummary"

import {
  ClinicalButton,
  ClinicalInput,
  ClinicalMessages,
  ClinicalDetails,
} from "./ClinicalFormControls"

interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  onChanged: () => void
  onAccessDenied: () => void
}

export function ConsultationCompletion({
  grantId,
  visit,
  onChanged,
  onAccessDenied,
}: Props) {

  const [reason, setReason] = useState("")

  const [finalizationConfirmed, setFinalizationConfirmed] =
    useState(false)

  const [completionConfirmed, setCompletionConfirmed] =
    useState(false)

  const [refreshRequired, setRefreshRequired] =
    useState(false)

  const mutation = useClinicalMutation(
    onAccessDenied,
  )

  const visitCode = visit.visit_code

  const basePath =
    `/doctor/consultations/${grantId}/` +
    encodeURIComponent(visitCode)

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      getConsultationReadiness(
        grantId,
        visitCode,
        signal,
      ),
    [grantId, visitCode],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${visitCode}:completion`,
    fetcher,
  )

  useEffect(() => {
    if (accessDenied) {
      onAccessDenied()
    }
  }, [accessDenied, onAccessDenied])

  function resetConfirmations() {
    setFinalizationConfirmed(false)
    setCompletionConfirmed(false)
  }

  function refreshReadiness() {

    if (mutation.saving) return

    mutation.clearMessages()

    resetConfirmations()

    setRefreshRequired(false)

    reload()
  }

  async function finalizeRecord() {

    if (
      !data ||
      !data.record ||
      !data.canFinalize ||
      !finalizationConfirmed ||
      refreshRequired ||
      mutation.saving ||
      loading ||
      error
    ) return

    const changeReason = reason.trim()

    if (
      changeReason.length < 3 ||
      changeReason.length > 500
    ) {
      mutation.setError(
        "Finalization reason must contain 3 to 500 characters.",
      )
      return
    }

    if (
      !window.confirm(
        "Finalize this medical record? " +
        "Future changes must be documented as amendments.",
      )
    ) return

    const expectedVersion =
      data.record.version_number

    const successful = await mutation.execute(
      (signal) =>
        clinicalApi.finalizeMedicalRecord(
          grantId,
          visitCode,
          {
            expected_version: expectedVersion,
            change_reason: changeReason,
          },
          signal,
        ),

      "Medical record finalized successfully.",

      () => {
        setReason("")
        resetConfirmations()
        setRefreshRequired(false)
        reload()
      },
    )

    if (!successful) {
      resetConfirmations()
      setRefreshRequired(true)
    }
  }

  async function completeConsultation() {

    if (
      !data ||
      !data.canComplete ||
      !completionConfirmed ||
      refreshRequired ||
      mutation.saving ||
      loading ||
      error
    ) return

    const pendingLabMessage =
      data.pendingLabCount > 0
        ? `\n\n${data.pendingLabCount} laboratory ` +
          "investigation(s) remain pending."
        : ""

    if (
      !window.confirm(
        "Complete this consultation? " +
        "New clinical entries will be restricted." +
        pendingLabMessage,
      )
    ) return

    const successful = await mutation.execute(
      (signal) =>
        clinicalApi.completeVisit(
          grantId,
          visitCode,
          signal,
        ),

      "Consultation completed successfully.",

      () => {
        resetConfirmations()
        setRefreshRequired(false)
        reload()

        // Refresh the parent consultation status.
        onChanged()
      },
    )

    if (!successful) {
      resetConfirmations()
      setRefreshRequired(true)
    }
  }

  if (accessDenied) return null

  const currentVisit = data?.visit ?? visit

  const completed =
    currentVisit.status === "completed"

  const cancelled =
    currentVisit.status === "cancelled"

  const linkClass =
    "rounded-lg border px-4 py-2 " +
    "text-sm font-medium hover:bg-muted"

  return (
    <div className="space-y-5">

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div className="flex items-center gap-3">

            <ClipboardCheck className="size-6 text-primary" />

            <div>
              <h2 className="text-lg font-semibold">
                Consultation completion
              </h2>

              <p className="text-sm text-muted-foreground">
                {visitCode}
              </p>
            </div>

          </div>

          <ClinicalButton
            disabled={mutation.saving || loading}
            onClick={refreshReadiness}
          >
            Refresh readiness
          </ClinicalButton>

        </div>

        <ClinicalDetails
          fields={[
            {
              label: "Patient",
              value: currentVisit.patient_name,
            },
            {
              label: "Doctor",
              value: currentVisit.doctor_name,
            },
            {
              label: "Hospital",
              value: currentVisit.hospital_name,
            },
            {
              label: "Visit status",
              value: formatLabel(currentVisit.status),
            },
          ]}
        />

        <div className="flex flex-wrap gap-2">

          <Link
            to={`${basePath}/medical-record`}
            className={linkClass}
          >
            Review medical record
          </Link>

          <Link
            to={`${basePath}/prescriptions`}
            className={linkClass}
          >
            Review prescriptions
          </Link>

          <Link
            to={`${basePath}/lab-reports`}
            className={linkClass}
          >
            Review laboratory reports
          </Link>

          <Link
            to={`${basePath}/versions`}
            className={linkClass}
          >
            View version history
          </Link>

        </div>

      </section>

      <ClinicalMessages
        error={mutation.error}
        success={mutation.success}
      />

      {refreshRequired && (
        <div
          role="alert"
          className="rounded-lg border border-amber-500/40 p-4 text-sm"
        >
          Refresh readiness before retrying the operation.
          The clinical data may have changed or the
          previous request outcome may be uncertain.
        </div>
      )}

      {loading && (
        <div
          role="status"
          className="rounded-xl border bg-card p-5 text-sm"
        >
          Checking consultation readiness...
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="space-y-3 rounded-xl border border-red-500/30 p-5"
        >
          <p className="font-medium text-red-600">
            Unable to verify consultation readiness.
          </p>

          <p className="text-sm text-muted-foreground">
            {error}
          </p>

          <ClinicalButton onClick={refreshReadiness}>
            Retry verification
          </ClinicalButton>
        </div>
      )}

      {!loading && !error && data && (
        <>

          {completed && (
            <section className="space-y-4 rounded-xl border border-green-500/30 bg-card p-5">

              <div className="flex items-center gap-3">

                <CheckCircle2 className="size-7 text-green-600" />

                <div>
                  <h2 className="font-semibold">
                    Consultation completed
                  </h2>

                  <p className="text-sm text-muted-foreground">
                    This consultation has been closed.
                  </p>
                </div>

              </div>

              <ClinicalDetails
                fields={[
                  {
                    label: "Completed at",
                    value: currentVisit.completed_at
                      ? formatDateTime(
                          currentVisit.completed_at,
                        )
                      : null,
                  },
                  {
                    label: "Medical record status",
                    value: data.record
                      ? formatLabel(data.record.status)
                      : null,
                  },
                  {
                    label: "Record version",
                    value: data.record?.version_number,
                  },
                  {
                    label: "Pending laboratory investigations",
                    value: data.pendingLabCount,
                  },
                ]}
              />

              <p className="text-sm text-muted-foreground">
                Existing finalized records can only be
                changed through documented amendments.
                Pending laboratory investigations may
                still be completed.
              </p>

              <Link
                to={`/doctor/consultations/${grantId}`}
                className="inline-block rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground"
              >
                Return to consultations
              </Link>

            </section>
          )}

          <ConsultationReadinessSummary
            readiness={data}
          />

          {!completed && !cancelled && (
            <>

              <section className="space-y-4 rounded-xl border bg-card p-5">

                <div className="flex items-center gap-2">

                  <LockKeyhole className="size-5" />

                  <h2 className="font-semibold">
                    Step 1 — Finalize medical record
                  </h2>

                </div>

                {data.record &&
                (
                  data.record.status === "finalized" ||
                  data.record.status === "amended"
                ) ? (

                  <div className="flex items-center gap-2 rounded-lg border p-4 text-sm">

                    <CheckCircle2 className="size-5 text-green-600" />

                    <span>
                      Medical record already finalized.
                    </span>

                  </div>

                ) : (

                  <>

                    {data.finalizationBlockers.length > 0 && (
                      <div className="space-y-2 rounded-lg border border-amber-500/40 p-4">

                        <p className="text-sm font-medium">
                          Resolve these requirements:
                        </p>

                        <ul className="list-inside list-disc space-y-1 text-sm">

                          {data.finalizationBlockers.map(
                            (blocker) => (
                              <li key={blocker}>
                                {blocker}
                              </li>
                            ),
                          )}

                        </ul>

                      </div>
                    )}

                    <form
                      className="space-y-4"
                      onSubmit={(event) => {
                        event.preventDefault()
                        void finalizeRecord()
                      }}
                    >

                      <fieldset
                        disabled={
                          mutation.saving ||
                          !data.canFinalize ||
                          refreshRequired
                        }
                        className="space-y-4"
                      >

                        <ClinicalInput
                          label="Finalization reason"
                          value={reason}
                          onChange={setReason}
                          required
                          multiline
                          maxLength={500}
                        />

                        <label className="flex items-start gap-3 rounded-lg border p-4">

                          <input
                            type="checkbox"
                            className="mt-1 size-4"
                            checked={finalizationConfirmed}
                            onChange={(event) =>
                              setFinalizationConfirmed(
                                event.target.checked,
                              )
                            }
                          />

                          <span className="text-sm">
                            I have reviewed the medical record,
                            diagnosis and treatment plan.
                            I understand that future changes
                            require documented amendments.
                          </span>

                        </label>

                        <ClinicalButton
                          type="submit"
                          primary
                          disabled={
                            !data.canFinalize ||
                            !finalizationConfirmed ||
                            reason.trim().length < 3 ||
                            reason.trim().length > 500 ||
                            mutation.saving ||
                            refreshRequired
                          }
                        >
                          {mutation.saving
                            ? "Processing..."
                            : "Finalize medical record"}
                        </ClinicalButton>

                      </fieldset>

                    </form>

                  </>
                )}

              </section>

              <section className="space-y-4 rounded-xl border bg-card p-5">

                <div className="flex items-center gap-2">

                  <ClipboardCheck className="size-5" />

                  <h2 className="font-semibold">
                    Step 2 — Complete consultation
                  </h2>

                </div>

                {data.completionBlockers.length > 0 && (
                  <div className="space-y-2 rounded-lg border border-amber-500/40 p-4">

                    <p className="text-sm font-medium">
                      Consultation cannot be completed yet.
                    </p>

                    <ul className="list-inside list-disc space-y-1 text-sm">

                      {data.completionBlockers.map(
                        (blocker) => (
                          <li key={blocker}>
                            {blocker}
                          </li>
                        ),
                      )}

                    </ul>

                  </div>
                )}

                {data.pendingLabCount > 0 && (
                  <p className="rounded-lg border border-amber-500/40 p-4 text-sm">

                    {data.pendingLabCount} laboratory
                    investigation(s) remain pending.
                    Completing this consultation does not
                    complete or cancel those investigations.

                  </p>
                )}

                <fieldset
                  disabled={
                    mutation.saving ||
                    !data.canComplete ||
                    refreshRequired
                  }
                  className="space-y-4"
                >

                  <label className="flex items-start gap-3 rounded-lg border p-4">

                    <input
                      type="checkbox"
                      className="mt-1 size-4"
                      checked={completionConfirmed}
                      onChange={(event) =>
                        setCompletionConfirmed(
                          event.target.checked,
                        )
                      }
                    />

                    <span className="text-sm">
                      I have reviewed the consultation and
                      outstanding investigations.
                      I understand that completing this
                      consultation restricts further
                      clinical entries.
                    </span>

                  </label>

                  <ClinicalButton
                    primary
                    disabled={
                      !data.canComplete ||
                      !completionConfirmed ||
                      mutation.saving ||
                      refreshRequired
                    }
                    onClick={() =>
                      void completeConsultation()
                    }
                  >
                    {mutation.saving
                      ? "Processing..."
                      : "Complete consultation"}
                  </ClinicalButton>

                </fieldset>

              </section>

            </>
          )}

        </>
      )}

      <footer className="rounded-lg border p-4 text-xs text-muted-foreground">

        Fictional academic workflow only.
        Readiness checks are advisory.
        Final authorization, clinical validation,
        version integrity and lifecycle enforcement
        remain the responsibility of the backend.

      </footer>

    </div>
  )
}
