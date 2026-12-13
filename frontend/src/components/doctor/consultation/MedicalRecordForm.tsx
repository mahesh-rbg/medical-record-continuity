import {
  useState,
  type FormEvent,
} from "react"

import type {
  CreateMedicalRecordRequest,
} from "@/types/clinical"

import {
  MEDICAL_RECORD_FIELDS,
} from "@/components/doctor/consultation/medical-record-fields"

type RecordField =
  typeof MEDICAL_RECORD_FIELDS[number]["key"]

type FormValues = Record<RecordField, string>

interface Props {
  initialValues?: CreateMedicalRecordRequest
  mode: "create" | "edit" | "amend"
  saving: boolean
  onSubmit: (
    values: CreateMedicalRecordRequest,
    reason: string,
  ) => Promise<void>
  onCancel: () => void
}

function buildInitialValues(
  initial?: CreateMedicalRecordRequest,
): FormValues {
  return Object.fromEntries(
    MEDICAL_RECORD_FIELDS.map(({ key }) => [
      key,
      initial?.[key] ?? "",
    ]),
  ) as FormValues
}

export function MedicalRecordForm({
  initialValues,
  mode,
  saving,
  onSubmit,
  onCancel,
}: Props) {

  const [values, setValues] = useState<FormValues>(
    () => buildInitialValues(initialValues),
  )

  const [reason, setReason] = useState("")
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault()

    if (saving) return

    setError(null)

    const payload: CreateMedicalRecordRequest = {}

    for (const field of MEDICAL_RECORD_FIELDS) {

      const value = values[field.key].trim()

      if (value.length > field.maxLength) {
        setError(`${field.label} exceeds the allowed length.`)
        return
      }

      const normalized = value || null

      const previous =
        initialValues?.[field.key]?.trim() || null

      if (
        mode === "create" ||
        normalized !== previous
      ) {
        payload[field.key] = normalized
      }
    }

    const changeReason = reason.trim()

    if (mode !== "create") {

      if (Object.keys(payload).length === 0) {
        setError("No clinical changes were made.")
        return
      }

      if (
        changeReason.length < 3 ||
        changeReason.length > 500
      ) {
        setError(
          "Change reason must contain 3–500 characters.",
        )
        return
      }
    }

    if (
      mode === "amend" &&
      !window.confirm(
        "Create an amendment to this finalized medical record? " +
        "The previous version will be preserved.",
      )
    ) {
      return
    }

    await onSubmit(payload, changeReason)
  }

  const title =
    mode === "create"
      ? "Create medical record"
      : mode === "edit"
        ? "Edit draft medical record"
        : "Amend finalized medical record"

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-5 rounded-xl border bg-card p-5"
    >
      <h2 className="text-lg font-semibold">
        {title}
      </h2>

      <p className="text-sm text-muted-foreground">
        Enter fictional clinical information only.
        Leave unavailable information blank.
        Blank fields are not treated as negative findings.
      </p>

      {mode === "amend" && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-4 text-sm">
          This is a controlled amendment. The previous
          medical record version will remain available
          in version history.
        </div>
      )}

      <fieldset
        disabled={saving}
        className="space-y-5"
      >
        <div className="grid gap-5 lg:grid-cols-2">

          {MEDICAL_RECORD_FIELDS.map((field) => (
            <label
              key={field.key}
              className="block space-y-2"
            >
              <span className="text-sm font-medium">
                {field.label}
              </span>

              {field.maxLength <= 150 ? (
                <input
                  type="text"
                  maxLength={field.maxLength}
                  value={values[field.key]}
                  onChange={(event) =>
                    setValues((previous) => ({
                      ...previous,
                      [field.key]: event.target.value,
                    }))
                  }
                  className="w-full rounded-lg border bg-background p-3 text-sm"
                />
              ) : (
                <textarea
                  rows={4}
                  maxLength={field.maxLength}
                  value={values[field.key]}
                  onChange={(event) =>
                    setValues((previous) => ({
                      ...previous,
                      [field.key]: event.target.value,
                    }))
                  }
                  className="w-full resize-y rounded-lg border bg-background p-3 text-sm"
                />
              )}

              <span className="block text-right text-xs text-muted-foreground">
                {values[field.key].length} / {field.maxLength}
              </span>
            </label>
          ))}

        </div>

        {mode !== "create" && (
          <label className="block space-y-2">

            <span className="text-sm font-medium">
              Reason for {mode === "amend" ? "amendment" : "change"} *
            </span>

            <textarea
              required
              minLength={3}
              maxLength={500}
              rows={3}
              value={reason}
              onChange={(event) =>
                setReason(event.target.value)
              }
              className="w-full rounded-lg border bg-background p-3 text-sm"
            />

          </label>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-500/30 p-3 text-sm text-red-600"
          >
            {error}
          </div>
        )}

        <div className="flex flex-wrap gap-3">

          <button
            type="submit"
            className="rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
          >
            {saving
              ? "Saving..."
              : mode === "create"
                ? "Create draft"
                : mode === "amend"
                  ? "Save amendment"
                  : "Save changes"}
          </button>

          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border px-4 py-2 text-sm"
          >
            Discard changes
          </button>

        </div>
      </fieldset>
    </form>
  )
}