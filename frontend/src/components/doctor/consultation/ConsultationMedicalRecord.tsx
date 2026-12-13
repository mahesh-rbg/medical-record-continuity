import {
  useCallback,
  useEffect,
  useState,
} from "react"

import axios from "axios"

import { clinicalApi } from "@/api/clinical"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  useClinicalMutation,
} from "@/hooks/use-clinical-mutation"

import {
  MedicalRecordForm,
} from "@/components/doctor/consultation/MedicalRecordForm"

import {
  MEDICAL_RECORD_FIELDS,
} from "@/components/doctor/consultation/medical-record-fields"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import type {
  ClinicalVisitResponse,
  ClinicalMedicalRecordResponse,
  CreateMedicalRecordRequest,
} from "@/types/clinical"

interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  onAccessDenied: () => void
}

type FormMode = "create" | "edit" | "amend"

export function ConsultationMedicalRecord({
  grantId,
  visit,
  onAccessDenied,
}: Props) {

  const [mode, setMode] =
    useState<FormMode | null>(null)

  const [savedRecord, setSavedRecord] =
    useState<ClinicalMedicalRecordResponse | null>(null)

  const mutation = useClinicalMutation(
    onAccessDenied,
  )

  const fetcher = useCallback(
    async (
      signal: AbortSignal,
    ): Promise<ClinicalMedicalRecordResponse | null> => {

      try {

        return await clinicalApi.getMedicalRecord(
          grantId,
          visit.visit_code,
          signal,
        )

      } catch (error) {

        if (
          axios.isAxiosError(error) &&
          error.response?.status === 404
        ) {
          return null
        }

        throw error
      }
    },
    [grantId, visit.visit_code],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${visit.visit_code}:medical-record`,
    fetcher,
  )

  useEffect(() => {

    if (accessDenied) {
      onAccessDenied()
    }

  }, [accessDenied, onAccessDenied])

  const record = savedRecord ?? data

  const canCreate =
    !record &&
    visit.status === "in_progress"

  const canEdit =
    record?.status === "draft" &&
    !record.is_archived &&
    visit.status === "in_progress"

  const canAmend =
    record !== null &&
    record !== undefined &&
    record.status !== "draft" &&
    !record.is_archived &&
    visit.status !== "cancelled"

  function refreshRecord() {

    if (mutation.saving) return

    setMode(null)
    setSavedRecord(null)
    mutation.clearMessages()
    reload()
  }

  function openForm(nextMode: FormMode) {

    mutation.clearMessages()
    setMode(nextMode)
  }

  function closeForm() {

    if (mutation.saving) return

    setMode(null)
    mutation.clearMessages()
  }

  async function handleSave(
    values: CreateMedicalRecordRequest,
    reason: string,
  ) {

    if (mutation.saving) return

    const onSaved = (
      result: ClinicalMedicalRecordResponse,
    ) => {

      setSavedRecord(result)
      setMode(null)
    }

    if (mode === "create" && canCreate) {

      await mutation.execute(
        (signal) =>
          clinicalApi.createMedicalRecord(
            grantId,
            visit.visit_code,
            values,
            signal,
          ),
        "Draft medical record created successfully.",
        onSaved,
      )

      return
    }

    if (!record) return

    const payload = {
      ...values,
      expected_version: record.version_number,
      change_reason: reason,
    }

    if (mode === "edit" && canEdit) {

      await mutation.execute(
        (signal) =>
          clinicalApi.updateMedicalRecord(
            grantId,
            visit.visit_code,
            payload,
            signal,
          ),
        "Medical record updated successfully.",
        onSaved,
      )

    } else if (mode === "amend" && canAmend) {

      await mutation.execute(
        (signal) =>
          clinicalApi.amendMedicalRecord(
            grantId,
            visit.visit_code,
            payload,
            signal,
          ),
        "Medical record amendment saved successfully.",
        onSaved,
      )
    }
  }

  if (accessDenied) return null

  if (loading) {

    return (
      <div
        role="status"
        className="rounded-xl border p-5"
      >
        Loading medical record...
      </div>
    )
  }

  if (error) {

    return (
      <div
        role="alert"
        className="space-y-3 rounded-xl border p-5"
      >
        <p className="text-sm text-red-600">
          {error}
        </p>

        <button
          type="button"
          onClick={refreshRecord}
          className="rounded-lg border px-4 py-2 text-sm"
        >
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-5">

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <h2 className="text-lg font-semibold">
            Medical record
          </h2>

          <div className="flex flex-wrap gap-2">

            <button
              type="button"
              disabled={mutation.saving}
              onClick={() => {

                if (
                  mode &&
                  !window.confirm(
                    "Discard unsaved changes and refresh?",
                  )
                ) return

                refreshRecord()
              }}
              className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
            >
              Refresh record
            </button>

            {!mode && canCreate && (
              <button
                type="button"
                onClick={() => openForm("create")}
                className="rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground"
              >
                Create medical record
              </button>
            )}

            {!mode && canEdit && (
              <button
                type="button"
                onClick={() => openForm("edit")}
                className="rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground"
              >
                Edit draft
              </button>
            )}

            {!mode && canAmend && (
              <button
                type="button"
                onClick={() => openForm("amend")}
                className="rounded-lg border px-4 py-2 text-sm"
              >
                Amend medical record
              </button>
            )}

          </div>
        </div>

        {!record ? (

          <div className="rounded-lg bg-muted p-4 text-sm text-muted-foreground">
            No medical record has been created for
            this consultation.
          </div>

        ) : (

          <>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

              <div>
                <p className="text-xs text-muted-foreground">
                  Record code
                </p>
                <p className="break-all text-sm font-medium">
                  {record.record_code}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">
                  Status
                </p>
                <p className="text-sm font-medium">
                  {formatLabel(record.status)}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">
                  Version
                </p>
                <p className="text-sm font-medium">
                  Version {record.version_number}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">
                  Doctor
                </p>
                <p className="text-sm">
                  {record.doctor_name}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">
                  Hospital
                </p>
                <p className="text-sm">
                  {record.hospital_name}
                </p>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">
                  Last updated
                </p>
                <p className="text-sm">
                  {formatDateTime(record.updated_at)}
                </p>
              </div>

              {record.finalized_at && (
                <div>
                  <p className="text-xs text-muted-foreground">
                    Finalized at
                  </p>
                  <p className="text-sm">
                    {formatDateTime(record.finalized_at)}
                  </p>
                </div>
              )}

            </div>

            {record.is_archived && (
              <p className="rounded-lg border p-3 text-sm">
                This medical record is archived and
                cannot be modified.
              </p>
            )}

            {record.status !== "draft" && (
              <p className="rounded-lg bg-muted p-3 text-sm text-muted-foreground">
                Finalized records cannot be directly
                edited. Corrections require a documented
                amendment.
              </p>
            )}

            <dl className="grid gap-4 lg:grid-cols-2">

              {MEDICAL_RECORD_FIELDS.map((field) => (
                <div
                  key={field.key}
                  className="min-w-0 rounded-lg border p-4"
                >
                  <dt className="mb-2 text-xs font-medium text-muted-foreground">
                    {field.label}
                  </dt>

                  <dd className="whitespace-pre-wrap break-words text-sm">
                    {record[field.key]?.trim() ||
                      "Not recorded"}
                  </dd>
                </div>
              ))}

            </dl>

          </>
        )}

      </section>

      {mode && (
        <MedicalRecordForm
          key={`${mode}:${record?.version_number ?? 0}`}
          mode={mode}
          initialValues={
            mode === "create"
              ? undefined
              : record ?? undefined
          }
          saving={mutation.saving}
          onSubmit={handleSave}
          onCancel={closeForm}
        />
      )}

      {mutation.error && (
        <div
          role="alert"
          className="space-y-2 rounded-lg border border-red-500/30 p-4 text-sm text-red-600"
        >
          <p>{mutation.error}</p>

          <p>
            If the record changed or the previous
            request outcome is uncertain, refresh
            before retrying.
          </p>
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