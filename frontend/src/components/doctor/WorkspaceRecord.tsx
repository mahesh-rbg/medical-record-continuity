
import type { ReactNode } from "react"

import {
  formatDate,
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

const fieldLabels: Record<string, string> = {
  patient_code: "Patient ID",
  visit_code: "Visit ID",
  record_code: "Medical record ID",
  prescription_code: "Prescription ID",
  report_code: "Lab report ID",
  referral_code: "Referral ID",
  follow_up_code: "Follow-up ID",
  appointment_code: "Appointment ID",
  masked_aadhaar: "Masked Aadhaar",
  date_of_birth: "Date of birth",
  height_cm: "Height",
  weight_kg: "Weight",
  temperature_c: "Temperature",
  systolic_bp: "Systolic blood pressure",
  diastolic_bp: "Diastolic blood pressure",
  pulse_rate: "Pulse rate",
  spo2_percent: "Oxygen saturation (SpO2)",
  respiratory_rate: "Respiratory rate",
  blood_glucose_mg_dl: "Blood glucose",
  bmi: "BMI",
  pain_score: "Pain score",
  diagnosis_code: "Diagnosis code",
  is_overdue: "Overdue",
}

const units: Record<string, string> = {
  height_cm: "cm",
  weight_kg: "kg",
  temperature_c: "°C",
  systolic_bp: "mmHg",
  diastolic_bp: "mmHg",
  pulse_rate: "bpm",
  spo2_percent: "%",
  respiratory_rate: "breaths/min",
  blood_glucose_mg_dl: "mg/dL",
  bmi: "kg/m²",
  pain_score: "/ 10",
  duration_days: "days",
}

const longTextFields = new Set([
  "address",
  "symptoms",
  "medical_history",
  "allergy_summary",
  "current_medications",
  "physical_examination",
  "provisional_diagnosis",
  "final_diagnosis",
  "treatment_plan",
  "clinical_notes",
  "patient_instructions",
  "general_instructions",
  "instructions",
  "clinical_summary",
  "referral_reason",
  "clinical_reason",
  "findings",
  "interpretation",
  "notes",
  "outcome_summary",
  "cancellation_reason",
  "closure_reason",
])

const dateFields = new Set([
  "date_of_birth",
  "start_date",
  "end_date",
  "onset_date",
])

const dateTimeFields = new Set([
  "visit_date",
  "prescription_date",
  "recommended_by",
])

function renderValue(
  field: string,
  value: unknown,
): ReactNode {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) {
    return (
      <span className="text-slate-400">
        {field in units
          ? "Not measured"
          : "Not recorded"}
      </span>
    )
  }

  if (typeof value === "boolean") {
    return value ? "Yes" : "No"
  }

  if (
    typeof value === "number" ||
    (
      field in units &&
      typeof value === "string" &&
      value.trim() !== "" &&
      Number.isFinite(Number(value))
    )
  ) {
    const unit = units[field]

    return unit
      ? `${value} ${unit}`
      : String(value)
  }

  if (typeof value === "string") {
    if (dateFields.has(field)) {
      return formatDate(value)
    }

    if (
      field.endsWith("_at") ||
      dateTimeFields.has(field)
    ) {
      return formatDateTime(value)
    }

    if (
      field === "status" ||
      field === "display_status" ||
      field === "priority" ||
      field === "severity" ||
      field.endsWith("_type") ||
      field === "result_flag" ||
      field === "gender"
    ) {
      return formatLabel(value)
    }

    return value
  }

  return String(value)
}

export function WorkspaceRecord({
  record,
  title,
  children,
}: {
  record: object
  title?: string
  children?: ReactNode
}) {
  const entries = Object.entries(record).filter(
    ([field]) => field !== "items",
  )

  const items = Object.entries(record).find(
    ([field]) => field === "items",
  )?.[1] as unknown

  return (
    <article className="min-w-0 rounded-xl border bg-white p-5 shadow-sm">

      {title && (
        <h3 className="mb-5 border-b pb-4 text-lg font-semibold">
          {title}
        </h3>
      )}

      <dl className="grid gap-x-6 gap-y-5 sm:grid-cols-2 xl:grid-cols-3">

        {entries.map(([field, value]) => (
          <div
            key={field}
            className={
              longTextFields.has(field)
                ? "min-w-0 sm:col-span-2 xl:col-span-3"
                : "min-w-0"
            }
          >
            <dt className="text-xs font-medium text-slate-500">
              {fieldLabels[field] ?? formatLabel(field)}
            </dt>

            <dd className="mt-1.5 whitespace-pre-wrap break-words text-sm text-slate-800">
              {renderValue(field, value)}
            </dd>
          </div>
        ))}

      </dl>

      {Array.isArray(items) && (
        <section className="mt-6 space-y-4 border-t pt-5">

          <h4 className="font-semibold">
            Prescription medicines
          </h4>

          {items.length === 0 && (
            <p className="text-sm text-slate-500">
              No medicines recorded.
            </p>
          )}

          {items.map((item, index) => (
            <WorkspaceRecord
              key={index}
              record={item}
              title={`Medicine ${index + 1}`}
            />
          ))}

        </section>
      )}

      {children && (
        <div className="mt-5 border-t pt-4">
          {children}
        </div>
      )}

    </article>
  )
}
