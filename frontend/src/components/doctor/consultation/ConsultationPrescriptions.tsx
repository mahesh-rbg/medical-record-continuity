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
  ClinicalPrescriptionResponse,
  CreatePrescriptionRequest,
} from "@/types/clinical"

import {
  ClinicalButton,
  ClinicalDetails,
  ClinicalMessages,
  ClinicalInput,
} from "./ClinicalFormControls"

import {
  PrescriptionForm,
} from "./PrescriptionForm"

import {
  MEDICINE_FIELDS,
} from "./prescription-fields"

interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  recordLocked: boolean
  onAccessDenied: () => void
}

const PAGE_SIZE = 10

export function ConsultationPrescriptions({
  grantId,
  visit,
  recordLocked,
  onAccessDenied,
}: Props) {

  const [page, setPage] = useState(0)

  const [creating, setCreating] = useState(false)

  const [editing, setEditing] =
    useState<ClinicalPrescriptionResponse | null>(null)

  const [cancelling, setCancelling] =
    useState<ClinicalPrescriptionResponse | null>(null)

  const [reason, setReason] = useState("")

  const mutation = useClinicalMutation(onAccessDenied)

  const visitCode = visit.visit_code

  const editable =
    visit.status === "in_progress" && !recordLocked

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      clinicalApi.getPrescriptions(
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
    `${grantId}:${visitCode}:prescriptions:${page}`,
    fetcher,
  )

  useEffect(() => {
    if (accessDenied) onAccessDenied()
  }, [accessDenied, onAccessDenied])

  const formOpen =
    creating || editing !== null || cancelling !== null

  function closeForms() {
    setCreating(false)
    setEditing(null)
    setCancelling(null)
    setReason("")
  }

  function refresh() {
    if (mutation.saving) return

    if (
      formOpen &&
      !window.confirm("Discard unsaved changes?")
    ) return

    closeForms()
    mutation.clearMessages()
    reload()
  }

  function afterSave() {
    closeForms()
    reload()
  }

  async function savePrescription(
    payload: CreatePrescriptionRequest,
  ) {

    if (!editable || mutation.saving) return

    if (editing) {

      await mutation.execute(
        (signal) =>
          clinicalApi.updatePrescription(
            grantId,
            visitCode,
            editing.prescription_code,
            {
              ...payload,
              expected_revision: editing.revision,
            },
            signal,
          ),
        "Draft prescription updated.",
        afterSave,
      )

    } else if (creating) {

      await mutation.execute(
        (signal) =>
          clinicalApi.createPrescription(
            grantId,
            visitCode,
            payload,
            signal,
          ),
        "Draft prescription created.",
        () => {
          setPage(0)
          afterSave()
        },
      )
    }
  }

  async function issuePrescription(
    prescription: ClinicalPrescriptionResponse,
  ) {

    if (
      !editable ||
      prescription.status !== "draft" ||
      mutation.saving
    ) return

    if (
      !window.confirm(
        "Issue this prescription? Issued prescriptions cannot be directly edited.",
      )
    ) return

    await mutation.execute(
      (signal) =>
        clinicalApi.issuePrescription(
          grantId,
          visitCode,
          prescription.prescription_code,
          {
            expected_revision: prescription.revision,
          },
          signal,
        ),
      "Prescription issued successfully.",
      afterSave,
    )
  }

  async function cancelPrescription() {

    if (!cancelling || mutation.saving) return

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
        "Confirm prescription cancellation?",
      )
    ) return

    await mutation.execute(
      (signal) =>
        clinicalApi.cancelPrescription(
          grantId,
          visitCode,
          cancelling.prescription_code,
          {
            expected_revision: cancelling.revision,
            cancellation_reason: cancellationReason,
          },
          signal,
        ),
      "Prescription cancelled.",
      afterSave,
    )
  }

  if (accessDenied) return null

  const prescriptions =
    data?.slice(0, PAGE_SIZE) ?? []

  return (
    <div className="space-y-5">

      <section className="space-y-3 rounded-xl border bg-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">

          <h2 className="text-lg font-semibold">
            Prescriptions
          </h2>

          <div className="flex flex-wrap gap-2">

            <ClinicalButton
              disabled={mutation.saving || loading}
              onClick={refresh}
            >
              Refresh prescriptions
            </ClinicalButton>

            {editable && !formOpen && !loading && !error && (
              <ClinicalButton
                primary
                onClick={() => {
                  mutation.clearMessages()
                  setCreating(true)
                }}
              >
                Create prescription
              </ClinicalButton>
            )}

          </div>
        </div>

        <p className="text-sm text-muted-foreground">
          Draft prescriptions are editable.
          Issued prescriptions are read-only
          except for documented cancellation.
        </p>

        {!editable && (
          <p className="text-sm text-muted-foreground">
            This consultation is closed or its record is locked.
            New prescriptions cannot be created.
          </p>
        )}
      </section>

      <ClinicalMessages
        error={mutation.error}
        success={mutation.success}
      />

      {loading && (
        <p role="status" className="rounded-lg border p-4">
          Loading prescriptions...
        </p>
      )}

      {error && (
        <div role="alert" className="rounded-lg border p-4 text-sm text-red-600">
          {error}
        </div>
      )}

      {!loading && !error && prescriptions.length === 0 && (
        <p className="rounded-lg border p-5 text-sm text-muted-foreground">
          No prescriptions recorded on this page.
        </p>
      )}

      {editable && (creating || editing) && !loading && !error && (
        <PrescriptionForm
          key={editing?.revision ?? "new"}
          prescription={editing ?? undefined}
          saving={mutation.saving}
          onSubmit={savePrescription}
          onCancel={() => {
            closeForms()
            mutation.clearMessages()
          }}
        />
      )}

      {cancelling && !loading && !error && (
        <form
          className="space-y-4 rounded-xl border bg-card p-5"
          onSubmit={(event) => {
            event.preventDefault()
            void cancelPrescription()
          }}
        >
          <h3 className="font-semibold">
            Cancel {cancelling.prescription_code}
          </h3>

          {cancelling.status === "issued" && (
            <p className="text-sm text-muted-foreground">
              This prescription has already been issued.
              Cancellation does not automatically notify
              the patient.
            </p>
          )}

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

              <ClinicalButton onClick={closeForms}>
                Close
              </ClinicalButton>
            </div>
          </fieldset>
        </form>
      )}

      {!loading && !error && prescriptions.map((prescription) => (
        <article
          key={prescription.prescription_code}
          className="space-y-4 rounded-xl border bg-card p-5"
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-semibold">
                {prescription.prescription_code}
              </h3>

              <p className="text-sm text-muted-foreground">
                {formatLabel(prescription.status)}
                {" · "}
                {formatDateTime(prescription.prescription_date)}
              </p>
            </div>

            <div className="flex flex-wrap gap-2">

              {editable && prescription.status === "draft" && (
                <>
                  <ClinicalButton
                    disabled={formOpen || mutation.saving}
                    onClick={() => {
                      mutation.clearMessages()
                      setEditing(prescription)
                    }}
                  >
                    Edit draft
                  </ClinicalButton>

                  <ClinicalButton
                    primary
                    disabled={formOpen || mutation.saving}
                    onClick={() =>
                      void issuePrescription(prescription)
                    }
                  >
                    Issue prescription
                  </ClinicalButton>
                </>
              )}

              {prescription.status !== "cancelled" && (
                <ClinicalButton
                  disabled={formOpen || mutation.saving}
                  onClick={() => {
                    mutation.clearMessages()
                    setReason("")
                    setCancelling(prescription)
                  }}
                >
                  Cancel prescription
                </ClinicalButton>
              )}

            </div>
          </div>

          <ClinicalDetails
            fields={[
              {
                label: "Prescribed by",
                value: prescription.doctor_name,
              },
              {
                label: "Hospital",
                value: prescription.hospital_name,
              },
              {
                label: "General instructions",
                value: prescription.general_instructions,
              },
              {
                label: "Issued at",
                value: prescription.issued_at
                  ? formatDateTime(prescription.issued_at)
                  : null,
              },
              {
                label: "Cancelled at",
                value: prescription.cancelled_at
                  ? formatDateTime(prescription.cancelled_at)
                  : null,
              },
              {
                label: "Cancellation reason",
                value: prescription.cancellation_reason,
              },
            ]}
          />

          {prescription.items.map((item) => (
            <section
              key={item.line_number}
              className="space-y-3 rounded-lg border p-4"
            >
              <h4 className="font-medium">
                {item.line_number}. {item.medicine_name}
              </h4>

              <ClinicalDetails
                fields={MEDICINE_FIELDS.map((field) => ({
                  label: field.label,
                  value: item[field.key],
                }))}
              />
            </section>
          ))}
        </article>
      ))}

      <div className="flex items-center justify-between gap-3">
        <ClinicalButton
          disabled={
            page === 0 ||
            loading ||
            formOpen ||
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
            formOpen ||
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
