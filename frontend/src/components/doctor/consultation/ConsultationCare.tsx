
import {
  useCallback,
  useEffect,
  useState,
} from "react"

import type { FormEvent } from "react"

import { careApi } from "@/api/care"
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

import type {
  CareAction,
  ClinicalReferral,
  ClinicalFollowUp,
  FollowUpType,
  CareTransitionRequest,
} from "@/types/care"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import {
  ClinicalButton,
  ClinicalDetails,
  ClinicalField,
  ClinicalInput,
  ClinicalMessages,
} from "./ClinicalFormControls"

interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  mode: "referrals" | "follow-ups"
  onAccessDenied: () => void
}

type CareItem = ClinicalReferral | ClinicalFollowUp

interface TransitionState {
  item: CareItem
  action: CareAction
}

const PAGE_SIZE = 10

const selectClass =
  "w-full rounded-lg border bg-background px-3 py-2 text-sm"

const followUpTypes: FollowUpType[] = [
  "general",
  "treatment_review",
  "lab_result_review",
  "medication_review",
  "post_procedure",
  "chronic_care",
]

function isReferral(
  item: CareItem,
): item is ClinicalReferral {
  return "referral_code" in item
}

function itemCode(item: CareItem) {
  return isReferral(item)
    ? item.referral_code
    : item.follow_up_code
}

function targetKey(
  doctorId: number,
  hospitalId: number,
) {
  return `${doctorId}:${hospitalId}`
}

export function ConsultationCare({
  grantId,
  visit,
  mode,
  onAccessDenied,
}: Props) {
  const referralMode = mode === "referrals"

  const title = referralMode
    ? "Referrals"
    : "Follow-ups"

  const [page, setPage] = useState(0)
  const [targetPage, setTargetPage] = useState(0)

  const [creating, setCreating] = useState(false)

  const [transition, setTransition] =
    useState<TransitionState | null>(null)

  const [target, setTarget] = useState("")
  const [reason, setReason] = useState("")
  const [instructions, setInstructions] = useState("")
  const [date, setDate] = useState("")

  const [priority, setPriority] =
    useState<"routine" | "urgent" | "emergency">(
      "routine",
    )

  const [followUpType, setFollowUpType] =
    useState<FollowUpType>("general")

  const [completedVisit, setCompletedVisit] =
    useState("")

  const [visitPage, setVisitPage] = useState(0)

  const mutation =
    useClinicalMutation(onAccessDenied)

  const fetchItems = useCallback(
    async (signal: AbortSignal): Promise<CareItem[]> => {
      const params = {
        offset: page * PAGE_SIZE,
        limit: PAGE_SIZE + 1,
      }

      return referralMode
        ? careApi.getReferrals(
            grantId,
            params,
            signal,
          )
        : careApi.getFollowUps(
            grantId,
            params,
            signal,
          )
    },
    [grantId, page, referralMode],
  )

  const items = useWorkspaceData(
    `${grantId}:${mode}:${page}`,
    fetchItems,
  )

  const fetchTargets = useCallback(
    (signal: AbortSignal) =>
      careApi.getTargets(
        grantId,
        {
          offset: targetPage * 50,
          limit: 51,
        },
        signal,
      ),
    [grantId, targetPage],
  )

  const targets = useWorkspaceData(
    `${grantId}:care-targets:${targetPage}`,
    fetchTargets,
  )

  const fetchCompletedVisits = useCallback(
    (signal: AbortSignal) =>
      clinicalApi.getVisits(
        grantId,
        {
          status: "completed",
          offset: visitPage * 50,
          limit: 51,
        },
        signal,
      ),
    [grantId, visitPage],
  )

  const completedVisits = useWorkspaceData(
    `${grantId}:care-completed-visits:${visitPage}`,
    fetchCompletedVisits,
  )

  const denied =
    items.accessDenied ||
    targets.accessDenied ||
    completedVisits.accessDenied

  useEffect(() => {
    if (denied) onAccessDenied()
  }, [denied, onAccessDenied])

  function resetForms() {
    setCreating(false)
    setTransition(null)
    setTarget("")
    setReason("")
    setInstructions("")
    setDate("")
    setPriority("routine")
    setFollowUpType("general")
    setCompletedVisit("")
  }

  function refresh() {
    if (mutation.saving) return

    if (
      (creating || transition) &&
      !window.confirm("Discard unsaved changes?")
    ) return

    resetForms()
    mutation.clearMessages()

    items.reload()
    targets.reload()
    completedVisits.reload()
  }

  function openCreate() {
    resetForms()
    mutation.clearMessages()
    setCreating(true)
  }

  function afterSave() {
    resetForms()
    setPage(0)
    items.reload()
    completedVisits.reload()
  }

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (
      mutation.saving ||
      visit.status === "cancelled"
    ) return

    const selected = targets.data?.find(
      (entry) =>
        targetKey(
          entry.doctor_id,
          entry.hospital_id,
        ) === target,
    )

    if (!selected) {
      mutation.setError(
        "Select a valid doctor and hospital.",
      )
      return
    }

    if (reason.trim().length < 3) {
      mutation.setError(
        "Enter a reason of at least 3 characters.",
      )
      return
    }

    let dateISO: string | null = null

    if (date) {
      const parsed = new Date(date)

      if (
        Number.isNaN(parsed.getTime()) ||
        parsed.getTime() <= Date.now()
      ) {
        mutation.setError(
          "Select a valid future date and time.",
        )
        return
      }

      dateISO = parsed.toISOString()
    }

    const common = {
      source_visit_code: visit.visit_code,
      target_doctor_id: selected.doctor_id,
      target_hospital_id: selected.hospital_id,
    }

    if (referralMode) {
      await mutation.execute(
        (signal) =>
          careApi.createReferral(
            grantId,
            {
              ...common,
              referral_reason: reason.trim(),
              clinical_summary:
                instructions.trim() || null,
              priority,
              recommended_by: dateISO,
            },
            signal,
          ),
        "Referral created successfully.",
        afterSave,
      )
    } else {
      if (!dateISO) {
        mutation.setError(
          "A follow-up due date is required.",
        )
        return
      }

      await mutation.execute(
        (signal) =>
          careApi.createFollowUp(
            grantId,
            {
              ...common,
              follow_up_type: followUpType,
              reason: reason.trim(),
              instructions:
                instructions.trim() || null,
              priority:
                priority === "urgent"
                  ? "urgent"
                  : "routine",
              due_at: dateISO,
            },
            signal,
          ),
        "Follow-up created successfully.",
        afterSave,
      )
    }
  }

  function openTransition(
    item: CareItem,
    action: CareAction,
  ) {
    if (!item.allowed_actions.includes(action)) return

    resetForms()
    mutation.clearMessages()
    setTransition({ item, action })
  }

  async function saveTransition(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!transition || mutation.saving) return

    const { item, action } = transition

    if (!item.allowed_actions.includes(action)) return

    if (
      action !== "accept" &&
      reason.trim().length < 3
    ) {
      mutation.setError(
        "Enter a reason or outcome summary.",
      )
      return
    }

    if (
      action === "complete" &&
      !completedVisit
    ) {
      mutation.setError(
        "Select a completed consultation.",
      )
      return
    }

    if (
      !window.confirm(
        `Confirm ${action} for ${itemCode(item)}?`,
      )
    ) return

    const payload: CareTransitionRequest = {
      action,
      reason:
        action === "accept"
          ? null
          : reason.trim(),
      completed_visit_code:
        action === "complete"
          ? completedVisit
          : null,
    }

    if (isReferral(item)) {
      await mutation.execute(
        (signal) =>
          careApi.transitionReferral(
            grantId,
            item.referral_code,
            payload,
            signal,
          ),
        "Referral status updated.",
        afterSave,
      )
    } else {
      await mutation.execute(
        (signal) =>
          careApi.transitionFollowUp(
            grantId,
            item.follow_up_code,
            payload,
            signal,
          ),
        "Follow-up status updated.",
        afterSave,
      )
    }
  }

  if (denied) return null

  const formOpen = creating || transition !== null

  const disabled =
    mutation.saving ||
    items.loading ||
    Boolean(items.error)

  const availableVisits =
    completedVisits.data?.slice(0, 50).filter(
      (entry) => {
        if (!transition) return false

        const item = transition.item

        const createdAt = isReferral(item)
          ? item.referred_at
          : item.recommended_at

        return (
          entry.visit_code !== item.source_visit_code &&
          new Date(entry.visit_date).getTime() >=
            new Date(createdAt).getTime()
        )
      },
    ) ?? []

  return (
    <div className="space-y-5">
      <section className="space-y-4 rounded-xl border bg-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">
              {title}
            </h2>

            <p className="text-sm text-muted-foreground">
              Care coordination for the verified patient.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <ClinicalButton
              disabled={mutation.saving}
              onClick={refresh}
            >
              Refresh
            </ClinicalButton>

            <ClinicalButton
              primary
              disabled={
                disabled ||
                formOpen ||
                visit.status === "cancelled"
              }
              onClick={openCreate}
            >
              {referralMode
                ? "Create referral"
                : "Create follow-up"}
            </ClinicalButton>
          </div>
        </div>

        <p className="text-sm text-muted-foreground">
          New recommendations use consultation{" "}
          {visit.visit_code}. Existing recommendations
          include authorized incoming and outgoing care.
        </p>
      </section>

      <ClinicalMessages
        error={mutation.error}
        success={mutation.success}
      />

      {creating && (
        <form
          onSubmit={create}
          className="space-y-4 rounded-xl border bg-card p-5"
        >
          <h3 className="font-semibold">
            {referralMode
              ? "New referral"
              : "New follow-up"}
          </h3>

          <fieldset
            disabled={mutation.saving}
            className="space-y-4"
          >
            <ClinicalField label="Target doctor and hospital">
              <select
                className={selectClass}
                value={target}
                required
                onChange={(event) =>
                  setTarget(event.target.value)
                }
              >
                <option value="">
                  Select doctor and hospital
                </option>

                {targets.data?.slice(0, 50)
                  .filter(
                    (entry) =>
                      !referralMode ||
                      entry.doctor_code !== visit.doctor_code ||
                      entry.hospital_id !== visit.hospital_id,
                  )
                  .map((entry) => (
                    <option
                      key={targetKey(
                        entry.doctor_id,
                        entry.hospital_id,
                      )}
                      value={targetKey(
                        entry.doctor_id,
                        entry.hospital_id,
                      )}
                    >
                      {entry.doctor_name} —{" "}
                      {entry.specialization} —{" "}
                      {entry.hospital_name}
                    </option>
                  ))}
              </select>
            </ClinicalField>

            {targets.loading && (
              <p role="status">Loading doctors...</p>
            )}

            {targets.error && (
              <p role="alert" className="text-red-600">
                {targets.error}
              </p>
            )}

            <div className="flex gap-2">
              <ClinicalButton
                disabled={targetPage === 0 || targets.loading}
                onClick={() => {
                  setTarget("")
                  setTargetPage((value) => value - 1)
                }}
              >
                Previous doctors
              </ClinicalButton>

              <ClinicalButton
                disabled={
                  targets.loading ||
                  (targets.data?.length ?? 0) <= 50
                }
                onClick={() => {
                  setTarget("")
                  setTargetPage((value) => value + 1)
                }}
              >
                More doctors
              </ClinicalButton>
            </div>

            {!referralMode && (
              <ClinicalField label="Follow-up type">
                <select
                  className={selectClass}
                  value={followUpType}
                  onChange={(event) =>
                    setFollowUpType(
                      event.target.value as FollowUpType,
                    )
                  }
                >
                  {followUpTypes.map((value) => (
                    <option key={value} value={value}>
                      {formatLabel(value)}
                    </option>
                  ))}
                </select>
              </ClinicalField>
            )}

            <ClinicalInput
              label="Clinical reason"
              value={reason}
              onChange={setReason}
              required
              multiline
              maxLength={2000}
            />

            <ClinicalInput
              label={
                referralMode
                  ? "Clinical summary"
                  : "Patient instructions"
              }
              value={instructions}
              onChange={setInstructions}
              multiline
              maxLength={5000}
            />

            <ClinicalField label="Priority">
              <select
                className={selectClass}
                value={priority}
                onChange={(event) =>
                  setPriority(
                    event.target.value as typeof priority,
                  )
                }
              >
                <option value="routine">Routine</option>
                <option value="urgent">Urgent</option>

                {referralMode && (
                  <option value="emergency">
                    Emergency
                  </option>
                )}
              </select>
            </ClinicalField>

            <ClinicalField
              label={
                referralMode
                  ? "Recommended by (optional)"
                  : "Follow-up due date"
              }
            >
              <input
                type="datetime-local"
                className={selectClass}
                value={date}
                required={!referralMode}
                onChange={(event) =>
                  setDate(event.target.value)
                }
              />

              <p className="text-xs text-muted-foreground">
                Date and time use your device's local timezone.
              </p>
            </ClinicalField>
          </fieldset>

          <div className="flex gap-2">
            <ClinicalButton
              type="submit"
              primary
              disabled={
                mutation.saving ||
                targets.loading ||
                Boolean(targets.error) ||
                !target
              }
            >
              {mutation.saving ? "Saving..." : "Save"}
            </ClinicalButton>

            <ClinicalButton
              disabled={mutation.saving}
              onClick={resetForms}
            >
              Cancel
            </ClinicalButton>
          </div>
        </form>
      )}

      {transition && (
        <form
          onSubmit={saveTransition}
          className="space-y-4 rounded-xl border bg-card p-5"
        >
          <h3 className="font-semibold">
            {formatLabel(transition.action)} —{" "}
            {itemCode(transition.item)}
          </h3>

          {transition.action !== "accept" && (
            <ClinicalInput
              label={
                transition.action === "complete"
                  ? "Outcome summary"
                  : "Reason"
              }
              value={reason}
              onChange={setReason}
              required
              multiline
              maxLength={2000}
            />
          )}

          {transition.action === "complete" && (
            <>
              <ClinicalField label="Completed consultation">
                <select
                  className={selectClass}
                  value={completedVisit}
                  required
                  disabled={mutation.saving}
                  onChange={(event) =>
                    setCompletedVisit(event.target.value)
                  }
                >
                  <option value="">
                    Select subsequent consultation
                  </option>

                  {availableVisits.map((entry) => (
                    <option
                      key={entry.visit_code}
                      value={entry.visit_code}
                    >
                      {entry.visit_code} —{" "}
                      {formatDateTime(entry.visit_date)}
                    </option>
                  ))}
                </select>
              </ClinicalField>

              {completedVisits.loading && (
                <p>Loading completed consultations...</p>
              )}

              {completedVisits.error && (
                <p role="alert" className="text-red-600">
                  {completedVisits.error}
                </p>
              )}

              {!completedVisits.loading &&
                availableVisits.length === 0 && (
                  <p className="text-sm text-muted-foreground">
                    No eligible completed consultation
                    on this page. Complete a subsequent
                    consultation before closing this
                    recommendation.
                  </p>
                )}

              <div className="flex gap-2">
                <ClinicalButton
                  disabled={
                    visitPage === 0 ||
                    completedVisits.loading ||
                    mutation.saving
                  }
                  onClick={() => {
                    setCompletedVisit("")
                    setVisitPage((value) => value - 1)
                  }}
                >
                  Previous visits
                </ClinicalButton>

                <ClinicalButton
                  disabled={
                    mutation.saving ||
                    completedVisits.loading ||
                    (completedVisits.data?.length ?? 0) <= 50
                  }
                  onClick={() => {
                    setCompletedVisit("")
                    setVisitPage((value) => value + 1)
                  }}
                >
                  More visits
                </ClinicalButton>
              </div>
            </>
          )}

          <div className="flex gap-2">
            <ClinicalButton
              primary
              type="submit"
              disabled={mutation.saving}
            >
              Confirm {transition.action}
            </ClinicalButton>

            <ClinicalButton
              disabled={mutation.saving}
              onClick={resetForms}
            >
              Close
            </ClinicalButton>
          </div>
        </form>
      )}

      {items.loading && (
        <p role="status" className="rounded-xl border p-5">
          Loading {title.toLowerCase()}...
        </p>
      )}

      {items.error && (
        <div role="alert" className="rounded-xl border p-5">
          <p className="text-red-600">{items.error}</p>

          <ClinicalButton onClick={refresh}>
            Retry
          </ClinicalButton>
        </div>
      )}

      {!items.loading &&
        !items.error &&
        items.data?.length === 0 && (
          <div className="rounded-xl border p-5">
            No authorized {title.toLowerCase()} found.
          </div>
        )}

      {!items.loading &&
        !items.error &&
        items.data?.slice(0, PAGE_SIZE).map((item) => {
          const referral = isReferral(item)

          const status = referral
            ? item.status
            : item.display_status

          return (
            <article
              key={itemCode(item)}
              className="space-y-4 rounded-xl border bg-card p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="font-semibold">
                    {referral
                      ? item.referral_reason
                      : item.reason}
                  </h3>

                  <p className="text-xs text-muted-foreground">
                    {itemCode(item)}
                  </p>
                </div>

                <span
                  className={
                    "rounded-full border px-3 py-1 text-xs " +
                    (status === "overdue"
                      ? "border-red-500 text-red-600"
                      : "text-muted-foreground")
                  }
                >
                  {formatLabel(status)}
                </span>
              </div>

              <ClinicalDetails
                fields={[
                  {
                    label: "Source consultation",
                    value: item.source_visit_code,
                  },
                  {
                    label: "Source doctor",
                    value: referral
                      ? item.referred_by_doctor_name
                      : item.recommended_by_doctor_name,
                  },
                  {
                    label: "Source hospital",
                    value: item.source_hospital_name,
                  },
                  {
                    label: "Target doctor",
                    value: item.target_doctor_name,
                  },
                  {
                    label: "Target hospital",
                    value: item.target_hospital_name,
                  },
                  {
                    label: "Priority",
                    value: formatLabel(item.priority),
                  },
                  {
                    label: "Recommended date",
                    value: referral
                      ? formatDateTime(item.recommended_by)
                      : formatDateTime(item.due_at),
                  },
                  {
                    label: referral
                      ? "Clinical summary"
                      : "Instructions",
                    value: referral
                      ? item.clinical_summary
                      : item.instructions,
                  },
                  {
                    label: "Outcome",
                    value: item.outcome_summary,
                  },
                  {
                    label: "Closure reason",
                    value: referral
                      ? item.closure_reason
                      : item.cancellation_reason,
                  },
                ]}
              />

              <div className="flex flex-wrap gap-2">
                {item.allowed_actions.map((action) => (
                  <ClinicalButton
                    key={action}
                    disabled={disabled || formOpen}
                    primary={
                      action === "accept" ||
                      action === "complete"
                    }
                    onClick={() =>
                      openTransition(item, action)
                    }
                  >
                    {formatLabel(action)}
                  </ClinicalButton>
                ))}
              </div>
            </article>
          )
        })}

      <div className="flex items-center justify-between gap-3">
        <ClinicalButton
          disabled={
            page === 0 ||
            disabled ||
            formOpen
          }
          onClick={() =>
            setPage((value) => value - 1)
          }
        >
          Previous
        </ClinicalButton>

        <span className="text-sm text-muted-foreground">
          Page {page + 1}
        </span>

        <ClinicalButton
          disabled={
            disabled ||
            formOpen ||
            (items.data?.length ?? 0) <= PAGE_SIZE
          }
          onClick={() =>
            setPage((value) => value + 1)
          }
        >
          Next
        </ClinicalButton>
      </div>
    </div>
  )
}
