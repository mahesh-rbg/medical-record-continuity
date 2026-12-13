import {
  useCallback,
  useEffect,
  useState,
  type FormEvent,
} from "react"

import {
  HeartPulse,
  Plus,
  Save,
  RefreshCw,
} from "lucide-react"

import { clinicalApi } from "@/api/clinical"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  useClinicalMutation,
} from "@/hooks/use-clinical-mutation"

import {
  formatDateTime,
  formatMeasurement,
  formatText,
} from "@/utils/formatters"

import type {
  ClinicalVisitResponse,
  ClinicalVitalSignResponse,
  CreateVitalSignRequest,
} from "@/types/clinical"


const PAGE_SIZE = 10


type MeasurementKey = Exclude<
  keyof CreateVitalSignRequest,
  "notes"
>


interface MeasurementDefinition {
  key: MeasurementKey
  label: string
  unit: string
  min: number
  max: number
  integer: boolean
}


const MEASUREMENTS: MeasurementDefinition[] = [

  {
    key: "height_cm",
    label: "Height",
    unit: "cm",
    min: 1,
    max: 300,
    integer: false,
  },

  {
    key: "weight_kg",
    label: "Weight",
    unit: "kg",
    min: 0.01,
    max: 1000,
    integer: false,
  },

  {
    key: "temperature_c",
    label: "Temperature",
    unit: "°C",
    min: 10,
    max: 60,
    integer: false,
  },

  {
    key: "systolic_bp",
    label: "Systolic blood pressure",
    unit: "mmHg",
    min: 1,
    max: 400,
    integer: true,
  },

  {
    key: "diastolic_bp",
    label: "Diastolic blood pressure",
    unit: "mmHg",
    min: 0,
    max: 300,
    integer: true,
  },

  {
    key: "pulse_rate",
    label: "Pulse rate",
    unit: "bpm",
    min: 0,
    max: 400,
    integer: true,
  },

  {
    key: "spo2_percent",
    label: "Oxygen saturation",
    unit: "%",
    min: 0,
    max: 100,
    integer: false,
  },

  {
    key: "respiratory_rate",
    label: "Respiratory rate",
    unit: "breaths/min",
    min: 0,
    max: 200,
    integer: true,
  },

  {
    key: "blood_glucose_mg_dl",
    label: "Blood glucose",
    unit: "mg/dL",
    min: 0,
    max: 3000,
    integer: false,
  },

  {
    key: "pain_score",
    label: "Pain score",
    unit: "/10",
    min: 0,
    max: 10,
    integer: true,
  },

]


type VitalForm = Record<MeasurementKey, string> & {
  notes: string
}


function emptyForm(): VitalForm {

  return {
    height_cm: "",
    weight_kg: "",
    temperature_c: "",
    systolic_bp: "",
    diastolic_bp: "",
    pulse_rate: "",
    spo2_percent: "",
    respiratory_rate: "",
    blood_glucose_mg_dl: "",
    pain_score: "",
    notes: "",
  }
}


function buildPayload(
  form: VitalForm,
): CreateVitalSignRequest {

  const values: Partial<
    Record<MeasurementKey, number>
  > = {}

  for (const field of MEASUREMENTS) {

    const raw = form[field.key].trim()

    if (!raw) continue

    const pattern = field.integer
      ? /^\d+$/
      : /^\d+(?:\.\d{1,2})?$/

    if (!pattern.test(raw)) {

      throw new Error(
        field.integer
          ? `${field.label} must be a whole number.`
          : `${field.label} must have at most two decimal places.`,
      )
    }

    const value = Number(raw)

    if (
      !Number.isFinite(value) ||
      value < field.min ||
      value > field.max
    ) {

      throw new Error(
        `${field.label} must be between ` +
        `${field.min} and ${field.max}.`,
      )
    }

    values[field.key] = value
  }

  if (Object.keys(values).length === 0) {

    throw new Error(
      "Enter at least one vital measurement.",
    )
  }

  if (
    values.systolic_bp !== undefined &&
    values.diastolic_bp !== undefined &&
    values.diastolic_bp > values.systolic_bp
  ) {

    throw new Error(
      "Diastolic blood pressure cannot exceed " +
      "systolic blood pressure.",
    )
  }

  const notes = form.notes.trim()

  if (notes.length > 2000) {

    throw new Error(
      "Notes cannot exceed 2000 characters.",
    )
  }


  return {
    height_cm:
      values.height_cm === undefined
        ? null
        : form.height_cm.trim(),

    weight_kg:
      values.weight_kg === undefined
        ? null
        : form.weight_kg.trim(),

    temperature_c:
      values.temperature_c === undefined
        ? null
        : form.temperature_c.trim(),

    systolic_bp: values.systolic_bp ?? null,

    diastolic_bp: values.diastolic_bp ?? null,

    pulse_rate: values.pulse_rate ?? null,

    spo2_percent:
      values.spo2_percent === undefined
        ? null
        : form.spo2_percent.trim(),

    respiratory_rate:
      values.respiratory_rate ?? null,

    blood_glucose_mg_dl:
      values.blood_glucose_mg_dl === undefined
        ? null
        : form.blood_glucose_mg_dl.trim(),

    pain_score: values.pain_score ?? null,

    notes: notes || null,
  }
}


interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  recordLocked: boolean
  onAccessDenied: () => void
}


export function ConsultationVitals({
  grantId,
  visit,
  recordLocked,
  onAccessDenied,
}: Props) {

  const [page, setPage] = useState(0)

  const [showForm, setShowForm] =
    useState(false)

  const [form, setForm] =
    useState<VitalForm>(emptyForm)

  const mutation = useClinicalMutation(
    onAccessDenied,
  )

  const editable =
    visit.status === "in_progress" && !recordLocked

  const fetcher = useCallback(

    (signal: AbortSignal) =>
      clinicalApi.getVitalSigns(
        grantId,
        visit.visit_code,
        {
          offset: page * PAGE_SIZE,
          limit: PAGE_SIZE + 1,
        },
        signal,
      ),

    [grantId, visit.visit_code, page],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${visit.visit_code}:vitals:${page}`,
    fetcher,
  )


  useEffect(() => {

    if (accessDenied) {
      onAccessDenied()
    }

  }, [accessDenied, onAccessDenied])


  function openForm() {

    mutation.clearMessages()

    setForm(emptyForm())
    setShowForm(true)
  }


  function closeForm() {

    mutation.clearMessages()

    setForm(emptyForm())
    setShowForm(false)
  }


  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault()

    if (!editable || mutation.saving) return

    mutation.clearMessages()

    let payload: CreateVitalSignRequest

    try {

      payload = buildPayload(form)

    } catch (error) {

      mutation.setError(
        error instanceof Error
          ? error.message
          : "Invalid vital measurements.",
      )

      return
    }

    await mutation.execute(

      (signal) =>
        clinicalApi.createVitalSign(
          grantId,
          visit.visit_code,
          payload,
          signal,
        ),

      "Vital signs recorded successfully.",

      () => {

        setForm(emptyForm())
        setShowForm(false)
        setPage(0)

        reload()
      },
    )
  }


  if (accessDenied) return null

  const measurements =
    data?.slice(0, PAGE_SIZE) ?? []

  const hasMore =
    (data?.length ?? 0) > PAGE_SIZE


  return (
    <div className="space-y-5">

      <section className="rounded-xl border bg-card p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div>

            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <HeartPulse className="size-5" />
              Vital signs
            </h2>

            <p className="mt-1 text-sm text-muted-foreground">
              Record and review measurements for
              this consultation.
            </p>

          </div>

          {editable && (
            <button
              type="button"
              disabled={mutation.saving}
              onClick={
                showForm ? closeForm : openForm
              }
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
            >
              <Plus className="size-4" />

              {showForm
                ? "Close form"
                : "Record vital signs"}

            </button>
          )}

        </div>

        {!editable && (
          <p className="mt-4 rounded-lg bg-muted p-3 text-sm text-muted-foreground">
            Measurements are read-only because
            this consultation is closed or its record is locked.
          </p>
        )}

      </section>

      {editable && showForm && (

        <form
          onSubmit={handleSubmit}
          className="space-y-5 rounded-xl border bg-card p-5"
        >

          <div>

            <h3 className="font-semibold">
              New measurement entry
            </h3>

            <p className="mt-1 text-sm text-muted-foreground">
              Enter only measurements that were actually
              taken. Leave unavailable measurements blank.
            </p>

          </div>

          <fieldset
            disabled={mutation.saving}
            className="space-y-5"
          >

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

              {MEASUREMENTS.map((field) => (

                <label
                  key={field.key}
                  className="block space-y-2"
                >

                  <span className="text-sm font-medium">
                    {field.label}
                    {" ("}
                    {field.unit}
                    {")"}
                  </span>

                  <input
                    type="number"
                    min={field.min}
                    max={field.max}
                    step={
                      field.integer ? 1 : 0.01
                    }
                    inputMode={
                      field.integer
                        ? "numeric"
                        : "decimal"
                    }
                    value={form[field.key]}
                    onChange={(event) => {

                      const value =
                        event.target.value

                      setForm((previous) => ({
                        ...previous,
                        [field.key]: value,
                      }))
                    }}
                    placeholder="Not measured"
                    className="w-full rounded-lg border bg-background p-3 text-sm"
                  />

                </label>
              ))}

            </div>

            <label className="block space-y-2">

              <span className="text-sm font-medium">
                Measurement notes
              </span>

              <textarea
                rows={4}
                maxLength={2000}
                value={form.notes}
                onChange={(event) =>
                  setForm((previous) => ({
                    ...previous,
                    notes: event.target.value,
                  }))
                }
                placeholder="Optional fictional measurement notes"
                className="w-full rounded-lg border bg-background p-3 text-sm"
              />

            </label>

            <div className="rounded-lg bg-muted p-3 text-sm text-muted-foreground">

              BMI is calculated by the server when
              both height and weight are available
              in the same measurement entry.

            </div>

            <div className="flex flex-wrap gap-3">

              <button
                type="submit"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
              >
                <Save className="size-4" />

                {mutation.saving
                  ? "Recording..."
                  : "Save measurements"}

              </button>

              <button
                type="button"
                onClick={closeForm}
                className="rounded-lg border px-4 py-2 text-sm"
              >
                Discard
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

      <div className="flex flex-wrap items-center justify-between gap-3">

        <h3 className="font-semibold">
          Measurement history
        </h3>

        <button
          type="button"
          disabled={mutation.saving || loading}
          onClick={reload}
          className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>

      </div>

      {loading && (
        <div
          role="status"
          className="rounded-xl border p-5"
        >
          Loading vital signs...
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="space-y-3 rounded-xl border p-5"
        >

          <p className="text-sm text-red-600">
            {error}
          </p>

          <button
            type="button"
            onClick={reload}
            className="rounded-lg border px-4 py-2 text-sm"
          >
            Retry
          </button>

        </div>
      )}

      {!loading &&
        !error &&
        measurements.length === 0 && (

        <div className="rounded-xl border bg-card p-8 text-center">

          <HeartPulse className="mx-auto mb-3 size-8 text-muted-foreground" />

          <h3 className="font-medium">
            No measurements recorded
          </h3>

          <p className="mt-2 text-sm text-muted-foreground">
            Vital measurements will appear here
            after they are recorded.
          </p>

        </div>
      )}

      {!loading &&
        !error &&
        measurements.map((measurement) => (

        <VitalMeasurementCard
          key={measurement.vital_id}
          measurement={measurement}
        />
      ))}

      <div className="flex items-center justify-between">

        <button
          type="button"
          disabled={
            page === 0 ||
            loading ||
            mutation.saving
          }
          onClick={() =>
            setPage((previous) => previous - 1)
          }
          className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
        >
          Previous
        </button>

        <span className="text-sm">
          Page {page + 1}
        </span>

        <button
          type="button"
          disabled={
            !hasMore ||
            loading ||
            mutation.saving
          }
          onClick={() =>
            setPage((previous) => previous + 1)
          }
          className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
        >
          Next
        </button>

      </div>

    </div>
  )
}


function VitalMeasurementCard({
  measurement,
}: {
  measurement: ClinicalVitalSignResponse
}) {

  return (
    <article className="space-y-4 rounded-xl border bg-card p-5">

      <div className="flex flex-wrap items-start justify-between gap-3">

        <div>

          <h3 className="font-semibold">
            {formatDateTime(
              measurement.measured_at,
            )}
          </h3>

          <p className="mt-1 text-xs text-muted-foreground">
            Recorded by{" "}
            {measurement.measured_by_doctor_name}
          </p>

        </div>

        <span className="rounded-full bg-muted px-3 py-1 text-xs">
          Entry #{measurement.vital_id}
        </span>

      </div>

      <dl className="grid grid-cols-2 gap-3 lg:grid-cols-3">

        {MEASUREMENTS.map((field) => (

          <div
            key={field.key}
            className="rounded-lg border p-3"
          >

            <dt className="text-xs text-muted-foreground">
              {field.label}
            </dt>

            <dd className="mt-1 text-base font-semibold">
              {formatMeasurement(
                measurement[field.key],
                field.unit,
              )}
            </dd>

          </div>
        ))}

        <div className="rounded-lg border p-3">

          <dt className="text-xs text-muted-foreground">
            BMI
          </dt>

          <dd className="mt-1 text-base font-semibold">
            {measurement.bmi === null
              ? "Not calculated"
              : `${measurement.bmi.toFixed(2)} kg/m²`}
          </dd>

        </div>

      </dl>

      <div className="border-t pt-3">

        <p className="text-xs text-muted-foreground">
          Measurement notes
        </p>

        <p className="mt-1 whitespace-pre-wrap break-words text-sm">
          {formatText(measurement.notes)}
        </p>

      </div>

    </article>
  )
}