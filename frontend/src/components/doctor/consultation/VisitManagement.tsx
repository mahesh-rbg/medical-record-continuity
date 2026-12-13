import {
  useState,
  type FormEvent,
} from "react"

import {
  Pencil,
  Save,
  XCircle,
} from "lucide-react"

import { clinicalApi } from "@/api/clinical"

import {
  useClinicalMutation,
} from "@/hooks/use-clinical-mutation"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import type {
  ClinicalVisitResponse,
  UpdateVisitRequest,
} from "@/types/clinical"


interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  recordLocked: boolean
  onChanged: () => void
  onAccessDenied: () => void
}


export function VisitManagement({
  grantId,
  visit,
  recordLocked,
  onChanged,
  onAccessDenied,
}: Props) {

  const [editing, setEditing] = useState(false)

  const [cancelling, setCancelling] =
    useState(false)

  const [visitType, setVisitType] =
    useState<UpdateVisitRequest["visit_type"]>(
      visit.visit_type,
    )

  const [chiefComplaint, setChiefComplaint] =
    useState(visit.chief_complaint)

  const [cancellationReason, setCancellationReason] =
    useState("")

  const mutation = useClinicalMutation(
    onAccessDenied,
  )

  const editable =
    visit.status === "in_progress" && !recordLocked


  function startEditing() {

    mutation.clearMessages()

    setVisitType(visit.visit_type)
    setChiefComplaint(visit.chief_complaint)

    setCancelling(false)
    setEditing(true)
  }


  function startCancellation() {

    mutation.clearMessages()

    setCancellationReason("")
    setEditing(false)
    setCancelling(true)
  }


  function closeForms() {

    setEditing(false)
    setCancelling(false)

    mutation.clearMessages()
  }


  async function handleUpdate(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault()

    if (!editable || mutation.saving) return

    const complaint = chiefComplaint.trim()

    if (
      complaint.length < 3 ||
      complaint.length > 2000
    ) {

      mutation.setError(
        "Chief complaint must contain 3–2000 characters.",
      )

      return
    }

    if (
      visitType === visit.visit_type &&
      complaint === visit.chief_complaint
    ) {

      mutation.setError(
        "No changes were made.",
      )

      return
    }

    await mutation.execute(

      (signal) =>
        clinicalApi.updateVisit(
          grantId,
          visit.visit_code,
          {
            visit_type: visitType,
            chief_complaint: complaint,
          },
          signal,
        ),

      "Consultation updated successfully.",

      () => {
        setEditing(false)
        onChanged()
      },
    )
  }


  async function handleCancellation(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault()

    if (!editable || mutation.saving) return

    const reason = cancellationReason.trim()

    if (
      reason.length < 5 ||
      reason.length > 1000
    ) {

      mutation.setError(
        "Cancellation reason must contain 5–1000 characters.",
      )

      return
    }

    const confirmed = window.confirm(
      "Cancel this consultation? " +
      "A cancelled consultation cannot be resumed.",
    )

    if (!confirmed) return

    await mutation.execute(

      (signal) =>
        clinicalApi.cancelVisit(
          grantId,
          visit.visit_code,
          {
            cancellation_reason: reason,
          },
          signal,
        ),

      "Consultation cancelled successfully.",

      () => {
        setCancelling(false)
        onChanged()
      },
    )
  }


  return (
    <div className="space-y-5">

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <h2 className="text-lg font-semibold">
            Visit details
          </h2>

          {editable && (
            <div className="flex flex-wrap gap-2">

              <button
                type="button"
                disabled={mutation.saving}
                onClick={startEditing}
                className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
              >
                <Pencil className="size-4" />
                Edit visit
              </button>

              <button
                type="button"
                disabled={mutation.saving}
                onClick={startCancellation}
                className="inline-flex items-center gap-2 rounded-lg border border-red-500/30 px-4 py-2 text-sm text-red-600 disabled:opacity-50"
              >
                <XCircle className="size-4" />
                Cancel visit
              </button>

            </div>
          )}

        </div>

        <dl className="grid gap-4 sm:grid-cols-2">

          <div>
            <dt className="text-xs text-muted-foreground">
              Visit code
            </dt>
            <dd className="text-sm font-medium">
              {visit.visit_code}
            </dd>
          </div>

          <div>
            <dt className="text-xs text-muted-foreground">
              Status
            </dt>
            <dd className="text-sm font-medium">
              {formatLabel(visit.status)}
            </dd>
          </div>

          <div>
            <dt className="text-xs text-muted-foreground">
              Visit type
            </dt>
            <dd className="text-sm font-medium">
              {formatLabel(visit.visit_type)}
            </dd>
          </div>

          <div>
            <dt className="text-xs text-muted-foreground">
              Visit date
            </dt>
            <dd className="text-sm">
              {formatDateTime(visit.visit_date)}
            </dd>
          </div>

          <div>
            <dt className="text-xs text-muted-foreground">
              Created
            </dt>
            <dd className="text-sm">
              {formatDateTime(visit.created_at)}
            </dd>
          </div>

          <div>
            <dt className="text-xs text-muted-foreground">
              Last updated
            </dt>
            <dd className="text-sm">
              {formatDateTime(visit.updated_at)}
            </dd>
          </div>

          <div className="sm:col-span-2">
            <dt className="text-xs text-muted-foreground">
              Chief complaint
            </dt>
            <dd className="mt-1 whitespace-pre-wrap break-words text-sm">
              {visit.chief_complaint}
            </dd>
          </div>

          {visit.completed_at && (
            <div>
              <dt className="text-xs text-muted-foreground">
                Completed at
              </dt>
              <dd className="text-sm">
                {formatDateTime(visit.completed_at)}
              </dd>
            </div>
          )}

        </dl>

        {!editable && (
          <p className="rounded-lg bg-muted p-3 text-sm text-muted-foreground">
            This visit is read-only.
          </p>
        )}

      </section>

      {editable && editing && (

        <form
          onSubmit={handleUpdate}
          className="space-y-4 rounded-xl border bg-card p-5"
        >

          <h2 className="font-semibold">
            Edit consultation
          </h2>

          <fieldset
            disabled={mutation.saving}
            className="space-y-4"
          >

            <label className="block space-y-2">

              <span className="text-sm font-medium">
                Visit type
              </span>

              <select
                value={visitType}
                onChange={(event) =>
                  setVisitType(
                    event.target.value as UpdateVisitRequest["visit_type"],
                  )
                }
                className="w-full rounded-lg border bg-background p-3 text-sm"
              >
                <option value="outpatient">
                  Outpatient
                </option>
                <option value="inpatient">
                  Inpatient
                </option>
                <option value="emergency">
                  Emergency
                </option>
                <option value="follow_up">
                  Follow-up
                </option>
              </select>

            </label>

            <label className="block space-y-2">

              <span className="text-sm font-medium">
                Chief complaint *
              </span>

              <textarea
                required
                minLength={3}
                maxLength={2000}
                rows={5}
                value={chiefComplaint}
                onChange={(event) =>
                  setChiefComplaint(event.target.value)
                }
                className="w-full rounded-lg border bg-background p-3 text-sm"
              />

            </label>

            <div className="flex flex-wrap gap-3">

              <button
                type="submit"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
              >
                <Save className="size-4" />
                {mutation.saving
                  ? "Saving..."
                  : "Save changes"}
              </button>

              <button
                type="button"
                onClick={closeForms}
                className="rounded-lg border px-4 py-2 text-sm"
              >
                Discard changes
              </button>

            </div>

          </fieldset>

        </form>
      )}

      {editable && cancelling && (

        <form
          onSubmit={handleCancellation}
          className="space-y-4 rounded-xl border border-red-500/30 bg-card p-5"
        >

          <h2 className="font-semibold text-red-600">
            Cancel consultation
          </h2>

          <p className="text-sm text-muted-foreground">
            Consultations containing clinical data cannot
            be cancelled through this operation.
            Cancellation does not permanently delete
            the visit.
          </p>

          <fieldset
            disabled={mutation.saving}
            className="space-y-4"
          >

            <label className="block space-y-2">

              <span className="text-sm font-medium">
                Cancellation reason *
              </span>

              <textarea
                required
                minLength={5}
                maxLength={1000}
                rows={4}
                value={cancellationReason}
                onChange={(event) =>
                  setCancellationReason(event.target.value)
                }
                className="w-full rounded-lg border bg-background p-3 text-sm"
              />

            </label>

            <div className="flex flex-wrap gap-3">

              <button
                type="submit"
                className="rounded-lg bg-red-600 px-4 py-2 text-sm text-white disabled:opacity-50"
              >
                {mutation.saving
                  ? "Cancelling..."
                  : "Confirm cancellation"}
              </button>

              <button
                type="button"
                onClick={closeForms}
                className="rounded-lg border px-4 py-2 text-sm"
              >
                Keep consultation
              </button>

            </div>

          </fieldset>

        </form>
      )}

      {mutation.error && (
        <div
          role="alert"
          className="rounded-lg border border-red-500/30 bg-red-500/5 p-4 text-sm text-red-600"
        >
          {mutation.error}
        </div>
      )}

      {mutation.success && (
        <div
          role="status"
          className="rounded-lg border p-4 text-sm text-green-600"
        >
          {mutation.success}
        </div>
      )}

    </div>
  )
}