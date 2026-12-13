import {
  useCallback,
  useEffect,
  useState,
} from "react"

import { clinicalApi } from "@/api/clinical"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  useClinicalMutation,
} from "@/hooks/use-clinical-mutation"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import type {
  ClinicalVisitResponse,
  ClinicalLabReportResponse,
  CreateLabOrderRequest,
  CompleteLabReportRequest,
} from "@/types/clinical"

import {
  ClinicalButton,
  ClinicalDetails,
  ClinicalInput,
  ClinicalMessages,
} from "./ClinicalFormControls"

import {
  LabOrderForm,
  LabResultForm,
} from "./LabForms"

interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  recordLocked: boolean
  onAccessDenied: () => void
}

type FormState =
  | { mode: "create" }
  | {
      mode: "edit" | "complete" | "cancel"
      report: ClinicalLabReportResponse
    }
  | null

const PAGE_SIZE = 10

export function ConsultationLabReports({
  grantId,
  visit,
  recordLocked,
  onAccessDenied,
}: Props) {

  const [page, setPage] = useState(0)

  const [form, setForm] = useState<FormState>(null)

  const [reason, setReason] = useState("")

  const mutation = useClinicalMutation(onAccessDenied)

  const visitCode = visit.visit_code

  const editable =
    visit.status === "in_progress" && !recordLocked

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      clinicalApi.getLabReports(
        grantId,
        visitCode,
        {
          offset: page * PAGE_SIZE,
          limit: PAGE_SIZE + 1,
        },
        signal,
      ),
    [grantId, visitCode, page],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${visitCode}:lab-reports:${page}`,
    fetcher,
  )

  useEffect(() => {
    if (accessDenied) onAccessDenied()
  }, [accessDenied, onAccessDenied])

  function closeForm() {
    setForm(null)
    setReason("")
  }

  function openForm(nextForm: FormState) {
    mutation.clearMessages()
    setReason("")
    setForm(nextForm)
  }

  function afterSave() {
    closeForm()
    reload()
  }

  function refresh() {
    if (mutation.saving) return

    if (
      form &&
      !window.confirm("Discard unsaved changes?")
    ) return

    closeForm()
    mutation.clearMessages()
    reload()
  }

  async function saveOrder(
    payload: CreateLabOrderRequest,
  ) {

    if (!editable || mutation.saving) return

    if (form?.mode === "create") {

      await mutation.execute(
        (signal) =>
          clinicalApi.createLabOrder(
            grantId,
            visitCode,
            payload,
            signal,
          ),
        "Laboratory order created.",
        () => {
          setPage(0)
          afterSave()
        },
      )

    } else if (form?.mode === "edit") {

      const report = form.report

      await mutation.execute(
        (signal) =>
          clinicalApi.updateLabOrder(
            grantId,
            visitCode,
            report.report_code,
            {
              ...payload,
              expected_revision: report.revision,
            },
            signal,
          ),
        "Laboratory order updated.",
        afterSave,
      )
    }
  }

  async function transition(
    report: ClinicalLabReportResponse,
    action: "collect" | "process",
  ) {

    if (mutation.saving || form) return

    if (
      action === "collect" &&
      report.status !== "ordered"
    ) return

    if (
      action === "process" &&
      report.status !== "ordered" &&
      report.status !== "sample_collected"
    ) return

    const payload = {
      expected_revision: report.revision,
    }

    if (action === "collect") {

      if (
        !window.confirm(
          "Confirm that the laboratory sample was collected?",
        )
      ) return

      await mutation.execute(
        (signal) =>
          clinicalApi.collectLabSample(
            grantId,
            visitCode,
            report.report_code,
            payload,
            signal,
          ),
        "Sample collection recorded.",
        afterSave,
      )

    } else {

      if (
        !window.confirm(
          "Mark this laboratory investigation as processing?",
        )
      ) return

      await mutation.execute(
        (signal) =>
          clinicalApi.processLabReport(
            grantId,
            visitCode,
            report.report_code,
            payload,
            signal,
          ),
        "Laboratory investigation is now processing.",
        afterSave,
      )
    }
  }

  async function completeReport(
    payload: CompleteLabReportRequest,
  ) {

    if (
      form?.mode !== "complete" ||
      mutation.saving
    ) return

    const report = form.report

    await mutation.execute(
      (signal) =>
        clinicalApi.completeLabReport(
          grantId,
          visitCode,
          report.report_code,
          payload,
          signal,
        ),
      "Laboratory report completed.",
      afterSave,
    )
  }

  async function cancelOrder() {

    if (
      form?.mode !== "cancel" ||
      mutation.saving
    ) return

    const cancellationReason = reason.trim()

    if (
      cancellationReason.length < 5 ||
      cancellationReason.length > 500
    ) {
      mutation.setError(
        "Cancellation reason must contain 5 to 500 characters.",
      )
      return
    }

    if (
      !window.confirm(
        "Confirm laboratory order cancellation?",
      )
    ) return

    const report = form.report

    await mutation.execute(
      (signal) =>
        clinicalApi.cancelLabOrder(
          grantId,
          visitCode,
          report.report_code,
          {
            expected_revision: report.revision,
            cancellation_reason: cancellationReason,
          },
          signal,
        ),
      "Laboratory order cancelled.",
      afterSave,
    )
  }

  if (accessDenied) return null

  const reports = data?.slice(0, PAGE_SIZE) ?? []

  return (
    <div className="space-y-5">

      <section className="space-y-3 rounded-xl border bg-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">

          <h2 className="text-lg font-semibold">
            Laboratory investigations
          </h2>

          <div className="flex flex-wrap gap-2">
            <ClinicalButton
              disabled={mutation.saving || loading}
              onClick={refresh}
            >
              Refresh reports
            </ClinicalButton>

            {editable && !form && !loading && !error && (
              <ClinicalButton
                primary
                onClick={() =>
                  openForm({ mode: "create" })
                }
              >
                Order laboratory test
              </ClinicalButton>
            )}
          </div>
        </div>

        <p className="text-sm text-muted-foreground">
          Manage test orders, sample collection,
          processing and laboratory results.
        </p>

        {!editable && (
          <p className="text-sm text-muted-foreground">
            The consultation is closed or its record is locked.
            Existing pending laboratory investigations
            may still be processed and completed.
          </p>
        )}
      </section>

      <ClinicalMessages
        error={mutation.error}
        success={mutation.success}
      />

      {loading && (
        <p role="status" className="rounded-lg border p-4">
          Loading laboratory reports...
        </p>
      )}

      {error && (
        <p role="alert" className="rounded-lg border p-4 text-sm text-red-600">
          {error}
        </p>
      )}

      {!loading && !error && reports.length === 0 && (
        <p className="rounded-lg border p-5 text-sm text-muted-foreground">
          No laboratory investigations recorded on this page.
        </p>
      )}

      {!loading && !error && (
        <>
          {editable && (form?.mode === "create" || form?.mode === "edit") && (
            <LabOrderForm
              key={
                form.mode === "edit"
                  ? form.report.revision
                  : "new"
              }
              report={
                form.mode === "edit"
                  ? form.report
                  : undefined
              }
              saving={mutation.saving}
              onSubmit={saveOrder}
              onCancel={closeForm}
            />
          )}

          {form?.mode === "complete" && (
            <LabResultForm
              key={form.report.revision}
              report={form.report}
              saving={mutation.saving}
              onSubmit={completeReport}
              onCancel={closeForm}
            />
          )}

          {form?.mode === "cancel" && (
            <form
              className="space-y-4 rounded-xl border bg-card p-5"
              onSubmit={(event) => {
                event.preventDefault()
                void cancelOrder()
              }}
            >
              <h3 className="font-semibold">
                Cancel {form.report.report_code}
              </h3>

              <fieldset
                disabled={mutation.saving}
                className="space-y-4"
              >
                <ClinicalInput
                  label="Cancellation reason"
                  value={reason}
                  onChange={setReason}
                  required
                  multiline
                  maxLength={500}
                />

                <div className="flex gap-2">
                  <ClinicalButton type="submit" primary>
                    Confirm cancellation
                  </ClinicalButton>

                  <ClinicalButton onClick={closeForm}>
                    Close
                  </ClinicalButton>
                </div>
              </fieldset>
            </form>
          )}
        </>
      )}

      {!loading && !error && reports.map((report) => {

        const disabled =
          form !== null || mutation.saving

        return (
          <article
            key={report.report_code}
            className="space-y-4 rounded-xl border bg-card p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="font-semibold">
                  {report.test_name}
                </h3>

                <p className="text-sm text-muted-foreground">
                  {report.report_code}
                  {" · "}
                  {formatLabel(report.status)}
                  {" · "}
                  {formatLabel(report.priority)}
                </p>
              </div>

              <div className="flex flex-wrap gap-2">

                {report.status === "ordered" && (
                  <>
                    {editable && (
                      <ClinicalButton
                        disabled={disabled}
                        onClick={() =>
                          openForm({ mode: "edit", report })
                        }
                      >
                        Edit order
                      </ClinicalButton>
                    )}

                    <ClinicalButton
                      disabled={disabled}
                      onClick={() =>
                        void transition(report, "collect")
                      }
                    >
                      Collect sample
                    </ClinicalButton>
                  </>
                )}

                {(report.status === "ordered" ||
                  report.status === "sample_collected") && (
                  <ClinicalButton
                    disabled={disabled}
                    onClick={() =>
                      void transition(report, "process")
                    }
                  >
                    Start processing
                  </ClinicalButton>
                )}

                {report.status === "processing" && (
                  <ClinicalButton
                    primary
                    disabled={disabled}
                    onClick={() =>
                      openForm({ mode: "complete", report })
                    }
                  >
                    Enter results
                  </ClinicalButton>
                )}

                {report.status !== "completed" &&
                  report.status !== "cancelled" && (
                  <ClinicalButton
                    disabled={disabled}
                    onClick={() =>
                      openForm({ mode: "cancel", report })
                    }
                  >
                    Cancel order
                  </ClinicalButton>
                )}

              </div>
            </div>

            <ClinicalDetails
              fields={[
                { label: "Test category", value: report.test_category },
                { label: "Laboratory", value: report.laboratory_name },
                { label: "Specimen type", value: report.specimen_type },
                { label: "Clinical reason", value: report.clinical_reason },
                { label: "Ordered by", value: report.doctor_name },
                { label: "Hospital", value: report.hospital_name },
                { label: "Ordered at", value: formatDateTime(report.ordered_at) },
                {
                  label: "Sample collected at",
                  value: report.sample_collected_at
                    ? formatDateTime(report.sample_collected_at)
                    : null,
                },
              ]}
            />

            {report.status === "completed" && (
              <section className="space-y-3 rounded-lg border p-4">
                <h4 className="font-medium">
                  Laboratory results
                </h4>

                <ClinicalDetails
                  fields={[
                    { label: "Result value", value: report.result_value },
                    { label: "Unit", value: report.result_unit },
                    { label: "Reference range", value: report.reference_range },
                    {
                      label: "Result flag",
                      value: report.result_flag
                        ? formatLabel(report.result_flag)
                        : null,
                    },
                    { label: "Findings", value: report.findings },
                    { label: "Interpretation", value: report.interpretation },
                    { label: "Notes", value: report.notes },
                    { label: "Reviewed by", value: report.reviewed_by_doctor_name },
                    {
                      label: "Reported at",
                      value: report.reported_at
                        ? formatDateTime(report.reported_at)
                        : null,
                    },
                  ]}
                />
              </section>
            )}

            {report.status === "cancelled" && (
              <ClinicalDetails
                fields={[
                  {
                    label: "Cancellation reason",
                    value: report.cancellation_reason,
                  },
                  {
                    label: "Cancelled at",
                    value: report.cancelled_at
                      ? formatDateTime(report.cancelled_at)
                      : null,
                  },
                ]}
              />
            )}

          </article>
        )
      })}

      <div className="flex items-center justify-between gap-3">
        <ClinicalButton
          disabled={
            page === 0 ||
            loading ||
            form !== null ||
            mutation.saving
          }
          onClick={() =>
            setPage((previous) => previous - 1)
          }
        >
          Previous
        </ClinicalButton>

        <span className="text-sm text-muted-foreground">
          Page {page + 1}
        </span>

        <ClinicalButton
          disabled={
            !data ||
            data.length <= PAGE_SIZE ||
            loading ||
            form !== null ||
            mutation.saving
          }
          onClick={() =>
            setPage((previous) => previous + 1)
          }
        >
          Next
        </ClinicalButton>
      </div>

    </div>
  )
}
