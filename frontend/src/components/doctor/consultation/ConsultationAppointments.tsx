import { useCallback, useState } from "react"
import type { FormEvent } from "react"

import { appointmentApi } from "@/api/appointments"
import { useWorkspaceData } from "@/hooks/use-workspace-data"
import { useClinicalMutation } from "@/hooks/use-clinical-mutation"

import {
  ClinicalField,
  ClinicalInput,
  ClinicalButton,
  ClinicalMessages,
  ClinicalDetails,
} from "./ClinicalFormControls"

import type {
  AppointmentType,
  AppointmentAction,
  ClinicalAppointment,
} from "@/types/appointment"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

interface Props {
  grantId: number
  onAccessDenied: () => void
}

const PAGE_SIZE = 10

const inputClass =
  "w-full rounded-lg border bg-background px-3 py-2 text-sm"

const panelClass =
  "space-y-4 rounded-xl border bg-card p-6"

const actionLabels: Record<AppointmentAction, string> = {
  confirm: "Confirm",
  check_in: "Check in",
  complete: "Complete",
  cancel: "Cancel",
  no_show: "Mark no show",
}

export function ConsultationAppointments({
  grantId,
  onAccessDenied,
}: Props) {
  const [page, setPage] = useState(0)
  const [creating, setCreating] = useState(false)

  const [appointmentType, setAppointmentType] =
    useState<AppointmentType>("consultation")

  const [careCode, setCareCode] = useState("")
  const [reason, setReason] = useState("")
  const [start, setStart] = useState("")
  const [end, setEnd] = useState("")
  const [notes, setNotes] = useState("")

  const [selected, setSelected] =
    useState<ClinicalAppointment | null>(null)

  const [action, setAction] =
    useState<AppointmentAction>("confirm")

  const [actionReason, setActionReason] = useState("")
  const [completedVisitCode, setCompletedVisitCode] =
    useState("")

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      appointmentApi.getAppointments(
        grantId,
        {
          offset: page * PAGE_SIZE,
          limit: PAGE_SIZE + 1,
        },
        signal,
      ),
    [grantId, page],
  )

  const query = useWorkspaceData(
    `appointments:${grantId}:${page}`,
    fetcher,
  )

  const mutation = useClinicalMutation(onAccessDenied)

  const items = query.data?.slice(0, PAGE_SIZE) ?? []
  const hasNext = (query.data?.length ?? 0) > PAGE_SIZE

  function resetCreate() {
    setCreating(false)
    setAppointmentType("consultation")
    setCareCode("")
    setReason("")
    setStart("")
    setEnd("")
    setNotes("")
  }

  function openCreate() {
    mutation.clearMessages()
    setSelected(null)
    setCreating(true)
  }

  async function createAppointment(event: FormEvent) {
    event.preventDefault()

    mutation.clearMessages()

    if (reason.trim().length < 3) {
      mutation.setError(
        "Enter an appointment reason of at least 3 characters.",
      )
      return
    }

    if (
      appointmentType !== "consultation" &&
      !careCode.trim()
    ) {
      mutation.setError("Enter the linked care code.")
      return
    }

    const startDate = new Date(start)
    const endDate = new Date(end)

    if (
      !Number.isFinite(startDate.getTime()) ||
      !Number.isFinite(endDate.getTime()) ||
      startDate.getTime() <= Date.now() ||
      endDate.getTime() <= startDate.getTime()
    ) {
      mutation.setError(
        "Enter a valid future appointment time range.",
      )
      return
    }

    if (
      endDate.getTime() - startDate.getTime() >
      8 * 60 * 60 * 1000
    ) {
      mutation.setError(
        "Appointment duration cannot exceed eight hours.",
      )
      return
    }

    await mutation.execute(
      (signal) =>
        appointmentApi.createAppointment(
          grantId,
          {
            appointment_type: appointmentType,
            care_code:
              appointmentType === "consultation"
                ? null
                : careCode.trim().toUpperCase(),
            appointment_reason: reason.trim(),
            scheduled_start_at: startDate.toISOString(),
            scheduled_end_at: endDate.toISOString(),
            notes: notes.trim() || null,
          },
          signal,
        ),
      "Appointment scheduled successfully.",
      () => {
        resetCreate()
        setPage(0)
        query.reload()
      },
    )
  }

  function selectAction(
    item: ClinicalAppointment,
    nextAction: AppointmentAction,
  ) {
    mutation.clearMessages()
    setCreating(false)
    setSelected(item)
    setAction(nextAction)
    setActionReason("")
    setCompletedVisitCode("")
  }

  async function submitAction(event: FormEvent) {
    event.preventDefault()

    if (!selected) return

    const needsOutcome =
      action === "complete" &&
      selected.appointment_type !== "consultation"

    if (
      (action === "cancel" || needsOutcome) &&
      actionReason.trim().length < 3
    ) {
      mutation.setError(
        "Enter a reason or outcome of at least 3 characters.",
      )
      return
    }

    if (
      action === "complete" &&
      !completedVisitCode.trim()
    ) {
      mutation.setError(
        "Enter a completed consultation code.",
      )
      return
    }

    await mutation.execute(
      (signal) =>
        appointmentApi.transitionAppointment(
          grantId,
          selected.appointment_code,
          {
            action,
            ...(actionReason.trim()
              ? { reason: actionReason.trim() }
              : {}),
            ...(action === "complete"
              ? {
                  completed_visit_code:
                    completedVisitCode.trim().toUpperCase(),
                }
              : {}),
          },
          signal,
        ),
      "Appointment status updated.",
      () => {
        setSelected(null)
        query.reload()
      },
    )
  }

  if (query.accessDenied) {
    return (
      <div className={panelClass}>
        <p>Appointment access is no longer authorized.</p>
        <ClinicalButton onClick={onAccessDenied}>
          Close workspace
        </ClinicalButton>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <section className={panelClass}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">
              Appointments
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Schedule and track care for the verified patient.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <ClinicalButton
              onClick={query.reload}
              disabled={mutation.saving}
            >
              Refresh
            </ClinicalButton>

            <ClinicalButton
              primary
              onClick={openCreate}
              disabled={mutation.saving}
            >
              Schedule appointment
            </ClinicalButton>
          </div>
        </div>

        <p className="text-sm text-muted-foreground">
          Linked appointments must be scheduled by the
          destination doctor at the authorized hospital.
        </p>
      </section>

      <ClinicalMessages
        error={mutation.error}
        success={mutation.success}
      />

      {creating && (
        <form
          className={panelClass}
          onSubmit={createAppointment}
        >
          <h3 className="text-lg font-semibold">
            New appointment
          </h3>

          <ClinicalField label="Appointment type">
            <select
              className={inputClass}
              value={appointmentType}
              disabled={mutation.saving}
              onChange={(event) => {
                setAppointmentType(
                  event.target.value as AppointmentType,
                )
                setCareCode("")
              }}
            >
              <option value="consultation">
                Consultation
              </option>
              <option value="referral">
                Referral
              </option>
              <option value="follow_up">
                Follow-up
              </option>
            </select>
          </ClinicalField>

          {appointmentType !== "consultation" && (
            <>
              <ClinicalInput
                label={
                  appointmentType === "referral"
                    ? "Accepted referral code"
                    : "Follow-up code"
                }
                value={careCode}
                onChange={setCareCode}
                maxLength={30}
                required
              />

              <p className="text-xs text-muted-foreground">
                Copy the code from the corresponding
                Referrals or Follow-ups section.
              </p>
            </>
          )}

          <ClinicalInput
            label="Appointment reason"
            value={reason}
            onChange={setReason}
            maxLength={2000}
            multiline
            required
          />

          <ClinicalField label="Start date and time">
            <input
              className={inputClass}
              type="datetime-local"
              value={start}
              onChange={(event) =>
                setStart(event.target.value)
              }
              required
              disabled={mutation.saving}
            />
          </ClinicalField>

          <ClinicalField label="End date and time">
            <input
              className={inputClass}
              type="datetime-local"
              value={end}
              onChange={(event) =>
                setEnd(event.target.value)
              }
              required
              disabled={mutation.saving}
            />
          </ClinicalField>

          <p className="text-xs text-muted-foreground">
            Date and time use your device's local timezone.
          </p>

          <ClinicalInput
            label="Additional notes"
            value={notes}
            onChange={setNotes}
            maxLength={2000}
            multiline
          />

          <div className="flex flex-wrap gap-2">
            <ClinicalButton
              type="submit"
              primary
              disabled={mutation.saving}
            >
              {mutation.saving ? "Saving..." : "Schedule"}
            </ClinicalButton>

            <ClinicalButton
              onClick={resetCreate}
              disabled={mutation.saving}
            >
              Cancel
            </ClinicalButton>
          </div>
        </form>
      )}

      {selected && (
        <form
          className={panelClass}
          onSubmit={submitAction}
        >
          <h3 className="text-lg font-semibold">
            {actionLabels[action]} appointment
          </h3>

          <p className="text-sm text-muted-foreground">
            {selected.appointment_code}
          </p>

          {action === "complete" && (
            <ClinicalInput
              label="Completed consultation code"
              value={completedVisitCode}
              onChange={setCompletedVisitCode}
              maxLength={30}
              required
            />
          )}

          {(action === "cancel" ||
            action === "complete") && (
            <ClinicalInput
              label={
                action === "cancel"
                  ? "Cancellation reason"
                  : "Clinical outcome"
              }
              value={actionReason}
              onChange={setActionReason}
              maxLength={2000}
              multiline
              required={
                action === "cancel" ||
                selected.appointment_type !== "consultation"
              }
            />
          )}

          {action === "no_show" && (
            <p className="text-sm text-muted-foreground">
              Confirm that the patient did not attend.
              Linked care recommendations will remain open.
            </p>
          )}

          <div className="flex flex-wrap gap-2">
            <ClinicalButton
              primary
              type="submit"
              disabled={mutation.saving}
            >
              {mutation.saving
                ? "Updating..."
                : actionLabels[action]}
            </ClinicalButton>

            <ClinicalButton
              onClick={() => setSelected(null)}
              disabled={mutation.saving}
            >
              Back
            </ClinicalButton>
          </div>
        </form>
      )}

      {query.loading && (
        <div className={panelClass}>
          Loading appointments...
        </div>
      )}

      {query.error && (
        <div className={panelClass}>
          <p className="text-sm text-destructive">
            {query.error}
          </p>
          <ClinicalButton onClick={query.reload}>
            Retry
          </ClinicalButton>
        </div>
      )}

      {!query.loading &&
        !query.error &&
        items.length === 0 && (
          <div className={panelClass}>
            No appointments found for this doctor and hospital.
          </div>
        )}

      {items.map((item) => (
        <article
          className={panelClass}
          key={item.appointment_code}
        >
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <h3 className="text-lg font-semibold">
                {item.appointment_reason}
              </h3>

              <p className="text-sm text-muted-foreground">
                {item.appointment_code}
              </p>
            </div>

            <span className="rounded-full border px-3 py-1 text-xs">
              {formatLabel(item.status)}
            </span>
          </div>

          <ClinicalDetails
            fields={[
              {
                label: "Appointment type",
                value: formatLabel(item.appointment_type),
              },
              {
                label: "Doctor",
                value: item.doctor_name,
              },
              {
                label: "Hospital",
                value: item.hospital_name,
              },
              {
                label: "Scheduled start",
                value: formatDateTime(
                  item.scheduled_start_at,
                ),
              },
              {
                label: "Scheduled end",
                value: formatDateTime(
                  item.scheduled_end_at,
                ),
              },
              {
                label: "Linked referral",
                value: item.referral_code,
              },
              {
                label: "Linked follow-up",
                value: item.follow_up_code,
              },
              {
                label: "Completed consultation",
                value: item.completed_visit_code,
              },
              {
                label: "Notes",
                value: item.notes,
              },
              {
                label: "Cancellation reason",
                value: item.cancellation_reason,
              },
            ]}
          />

          {item.allowed_actions.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {item.allowed_actions.map((nextAction) => (
                <ClinicalButton
                  key={nextAction}
                  primary={
                    nextAction !== "cancel" &&
                    nextAction !== "no_show"
                  }
                  disabled={mutation.saving}
                  onClick={() =>
                    selectAction(item, nextAction)
                  }
                >
                  {actionLabels[nextAction]}
                </ClinicalButton>
              ))}
            </div>
          )}
        </article>
      ))}

      <div className="flex items-center justify-between gap-3">
        <ClinicalButton
          disabled={
            page === 0 ||
            query.loading ||
            mutation.saving
          }
          onClick={() => setPage((value) => value - 1)}
        >
          Previous
        </ClinicalButton>

        <span className="text-sm text-muted-foreground">
          Page {page + 1}
        </span>

        <ClinicalButton
          disabled={
            !hasNext ||
            query.loading ||
            mutation.saving
          }
          onClick={() => setPage((value) => value + 1)}
        >
          Next
        </ClinicalButton>
      </div>
    </div>
  )
}
