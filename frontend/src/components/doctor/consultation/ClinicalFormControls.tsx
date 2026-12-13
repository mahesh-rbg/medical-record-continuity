import type { ReactNode } from "react"

interface FieldProps {
  label: string
  children: ReactNode
}

export function ClinicalField({
  label,
  children,
}: FieldProps) {
  return (
    <label className="block space-y-2">
      <span className="text-sm font-medium">
        {label}
      </span>
      {children}
    </label>
  )
}

interface InputProps {
  label: string
  value: string
  onChange: (value: string) => void
  required?: boolean
  maxLength?: number
  type?: "text" | "number" | "date"
  multiline?: boolean
}

export function ClinicalInput({
  label,
  value,
  onChange,
  required = false,
  maxLength,
  type = "text",
  multiline = false,
}: InputProps) {

  const className =
    "w-full rounded-lg border bg-background px-3 py-2 text-sm"

  return (
    <ClinicalField label={label}>
      {multiline ? (
        <textarea
          className={className}
          value={value}
          required={required}
          maxLength={maxLength}
          rows={3}
          onChange={(event) =>
            onChange(event.target.value)
          }
        />
      ) : (
        <input
          className={className}
          type={type}
          value={value}
          required={required}
          maxLength={maxLength}
          onChange={(event) =>
            onChange(event.target.value)
          }
        />
      )}
    </ClinicalField>
  )
}

interface ButtonProps {
  children: ReactNode
  onClick?: () => void
  disabled?: boolean
  type?: "button" | "submit"
  primary?: boolean
}

export function ClinicalButton({
  children,
  onClick,
  disabled = false,
  type = "button",
  primary = false,
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={
        "rounded-lg px-4 py-2 text-sm font-medium " +
        "disabled:cursor-not-allowed disabled:opacity-50 " +
        (primary
          ? "bg-primary text-primary-foreground"
          : "border bg-background")
      }
    >
      {children}
    </button>
  )
}

export function ClinicalMessages({
  error,
  success,
}: {
  error: string | null
  success: string | null
}) {
  return (
    <>
      {error && (
        <div
          role="alert"
          className="space-y-2 rounded-lg border border-red-500/30 p-4 text-sm text-red-600"
        >
          <p>{error}</p>
          <p>
            Refresh the clinical data before retrying
            if the record changed or the request
            outcome is uncertain.
          </p>
        </div>
      )}

      {success && (
        <div
          role="status"
          className="rounded-lg border p-4 text-sm text-green-600"
        >
          {success}
        </div>
      )}
    </>
  )
}

export function ClinicalDetails({
  fields,
}: {
  fields: Array<{
    label: string
    value: string | number | null | undefined
  }>
}) {
  return (
    <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {fields.map(({ label, value }) => (
        <div
          key={label}
          className="min-w-0 rounded-lg border p-3"
        >
          <dt className="mb-1 text-xs text-muted-foreground">
            {label}
          </dt>

          <dd className="whitespace-pre-wrap break-words text-sm">
            {value === null ||
            value === undefined ||
            value === ""
              ? "Not recorded"
              : value}
          </dd>
        </div>
      ))}
    </dl>
  )
}
