import { useState } from "react"

import type {
  ClinicalLabReportResponse,
  CreateLabOrderRequest,
  CompleteLabReportRequest,
} from "@/types/clinical"

import {
  ClinicalButton,
  ClinicalField,
  ClinicalInput,
} from "./ClinicalFormControls"

interface OrderProps {
  report?: ClinicalLabReportResponse
  saving: boolean
  onSubmit: (payload: CreateLabOrderRequest) => void
  onCancel: () => void
}

const ORDER_FIELDS = [
  { key: "test_name", label: "Test name", max: 200 },
  { key: "test_category", label: "Test category", max: 100 },
  { key: "laboratory_name", label: "Laboratory name", max: 200 },
  { key: "specimen_type", label: "Specimen type", max: 100 },
  { key: "clinical_reason", label: "Clinical reason", max: 2000 },
] as const

export function LabOrderForm({
  report,
  saving,
  onSubmit,
  onCancel,
}: OrderProps) {

  const [values, setValues] = useState({
    test_name: report?.test_name ?? "",
    test_category: report?.test_category ?? "",
    laboratory_name: report?.laboratory_name ?? "",
    specimen_type: report?.specimen_type ?? "",
    clinical_reason: report?.clinical_reason ?? "",
  })

  const [priority, setPriority] = useState<
    "routine" | "urgent" | "stat"
  >(report?.priority ?? "routine")

  const [error, setError] = useState<string | null>(null)

  return (
    <form
      className="space-y-4 rounded-xl border bg-card p-5"
      onSubmit={(event) => {
        event.preventDefault()

        if (saving) return

        setError(null)

        if (
          values.test_name.trim().length < 2 ||
          values.test_name.trim().length > 200
        ) {
          setError(
            "Test name must contain 2 to 200 characters.",
          )
          return
        }

        onSubmit({
          test_name: values.test_name.trim(),
          test_category: values.test_category.trim() || null,
          laboratory_name: values.laboratory_name.trim() || null,
          specimen_type: values.specimen_type.trim() || null,
          clinical_reason: values.clinical_reason.trim() || null,
          priority,
        })
      }}
    >
      <h3 className="font-semibold">
        {report ? "Edit laboratory order" : "Create laboratory order"}
      </h3>

      <fieldset
        disabled={saving}
        className="space-y-4"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          {ORDER_FIELDS.map((field) => (
            <ClinicalInput
              key={field.key}
              label={field.label}
              value={values[field.key]}
              required={field.key === "test_name"}
              maxLength={field.max}
              multiline={field.key === "clinical_reason"}
              onChange={(value) =>
                setValues((previous) => ({
                  ...previous,
                  [field.key]: value,
                }))
              }
            />
          ))}

          <ClinicalField label="Priority">
            <select
              value={priority}
              className="w-full rounded-lg border bg-background px-3 py-2 text-sm"
              onChange={(event) =>
                setPriority(
                  event.target.value as typeof priority,
                )
              }
            >
              <option value="routine">Routine</option>
              <option value="urgent">Urgent</option>
              <option value="stat">STAT</option>
            </select>
          </ClinicalField>
        </div>

        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}

        <div className="flex flex-wrap gap-2">
          <ClinicalButton type="submit" primary>
            {saving ? "Saving..." : "Save laboratory order"}
          </ClinicalButton>

          <ClinicalButton onClick={onCancel}>
            Close form
          </ClinicalButton>
        </div>
      </fieldset>
    </form>
  )
}

interface ResultProps {
  report: ClinicalLabReportResponse
  saving: boolean
  onSubmit: (payload: CompleteLabReportRequest) => void
  onCancel: () => void
}

const RESULT_FIELDS = [
  { key: "result_value", label: "Result value", max: 255 },
  { key: "result_unit", label: "Result unit", max: 50 },
  { key: "reference_range", label: "Reference range", max: 150 },
  { key: "findings", label: "Findings", max: 10000 },
  { key: "interpretation", label: "Interpretation", max: 10000 },
  { key: "notes", label: "Additional notes", max: 10000 },
] as const

export function LabResultForm({
  report,
  saving,
  onSubmit,
  onCancel,
}: ResultProps) {

  const [values, setValues] = useState({
    result_value: "",
    result_unit: "",
    reference_range: "",
    findings: "",
    interpretation: "",
    notes: "",
  })

  const [flag, setFlag] = useState<
    "" | "normal" | "abnormal" | "critical" | "not_applicable"
  >("")

  const [error, setError] = useState<string | null>(null)

  return (
    <form
      className="space-y-4 rounded-xl border bg-card p-5"
      onSubmit={(event) => {
        event.preventDefault()

        if (saving) return

        setError(null)

        if (
          !values.result_value.trim() &&
          !values.findings.trim()
        ) {
          setError(
            "Enter a result value or laboratory findings.",
          )
          return
        }

        if (
          values.result_unit.trim() &&
          !values.result_value.trim()
        ) {
          setError(
            "A result unit requires a result value.",
          )
          return
        }

        if (
          !window.confirm(
            "Complete this laboratory report? Completed results cannot be directly edited.",
          )
        ) return

        onSubmit({
          expected_revision: report.revision,
          result_value: values.result_value.trim() || null,
          result_unit: values.result_unit.trim() || null,
          reference_range: values.reference_range.trim() || null,
          findings: values.findings.trim() || null,
          interpretation: values.interpretation.trim() || null,
          notes: values.notes.trim() || null,
          result_flag: flag || null,
        })
      }}
    >
      <h3 className="font-semibold">
        Complete laboratory report
      </h3>

      <p className="text-sm text-muted-foreground">
        {report.report_code} — {report.test_name}
      </p>

      <p className="text-sm text-muted-foreground">
        Enter fictional laboratory results.
        Result flags are selected by the doctor,
        not automatically inferred by the application.
      </p>

      <fieldset
        disabled={saving}
        className="space-y-4"
      >
        <div className="grid gap-4 sm:grid-cols-2">

          {RESULT_FIELDS.map((field) => (
            <ClinicalInput
              key={field.key}
              label={field.label}
              value={values[field.key]}
              maxLength={field.max}
              multiline={field.max === 10000}
              onChange={(value) =>
                setValues((previous) => ({
                  ...previous,
                  [field.key]: value,
                }))
              }
            />
          ))}

          <ClinicalField label="Result flag">
            <select
              value={flag}
              className="w-full rounded-lg border bg-background px-3 py-2 text-sm"
              onChange={(event) =>
                setFlag(event.target.value as typeof flag)
              }
            >
              <option value="">Not recorded</option>
              <option value="normal">Normal</option>
              <option value="abnormal">Abnormal</option>
              <option value="critical">Critical</option>
              <option value="not_applicable">Not applicable</option>
            </select>
          </ClinicalField>
        </div>

        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}

        <div className="flex flex-wrap gap-2">
          <ClinicalButton type="submit" primary>
            {saving ? "Saving..." : "Complete report"}
          </ClinicalButton>

          <ClinicalButton onClick={onCancel}>
            Close form
          </ClinicalButton>
        </div>
      </fieldset>
    </form>
  )
}
