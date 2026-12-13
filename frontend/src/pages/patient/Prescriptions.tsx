
import { useCallback, useState } from "react"

import { patientApi } from "@/api/patient"
import { usePatientData } from "@/hooks/use-patient-data"

import { ClinicalPage } from "@/components/shared/ClinicalPage"

import {
  ClinicalCard,
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import { LoadingState } from "@/components/shared/LoadingState"
import { ErrorState } from "@/components/shared/ErrorState"
import { EmptyState } from "@/components/shared/EmptyState"

import type { Prescription } from "@/types/patient"

import {
  formatDate,
  formatDateTime,
  formatText,
} from "@/utils/formatters"

function PrescriptionMedicines({
  code,
}: {
  code: string
}) {
  const fetchDetails = useCallback(
    (signal: AbortSignal) =>
      patientApi.getPrescription(code, signal),
    [code],
  )

  const { data, loading, error, reload } =
    usePatientData(fetchDetails)

  if (loading) return <LoadingState />

  if (error || !data) {
    return (
      <ErrorState
        message={error ?? "Prescription unavailable."}
        onRetry={reload}
      />
    )
  }

  if (data.items.length === 0) {
    return (
      <EmptyState title="No medicine items recorded" />
    )
  }

  return (
    <div className="space-y-4">
      <h3 className="font-semibold">
        Prescribed medicines
      </h3>

      {data.items.map((item) => (
        <section
          key={item.line_number}
          className="space-y-4 rounded-xl border bg-slate-50 p-4"
        >
          <h4 className="font-semibold text-teal-800">
            {item.line_number}. {item.medicine_name}
          </h4>

          <ClinicalFields fields={[
            { label: "Generic name", value: formatText(item.generic_name) },
            { label: "Strength", value: formatText(item.strength) },
            { label: "Dosage form", value: formatText(item.dosage_form) },
            { label: "Dose", value: item.dose },
            { label: "Frequency", value: item.frequency },
            { label: "Route", value: item.route },
            {
              label: "Duration",
              value: item.duration_days === null
                ? "Not recorded"
                : `${item.duration_days} days`,
            },
            {
              label: "Quantity",
              value: item.quantity === null
                ? "Not recorded"
                : `${item.quantity} ${item.quantity_unit ?? ""}`,
            },
            { label: "Start date", value: formatDate(item.start_date) },
            { label: "End date", value: formatDate(item.end_date) },
            { label: "Instructions", value: formatText(item.instructions) },
          ]} />
        </section>
      ))}
    </div>
  )
}

function PrescriptionCard({
  prescription,
}: {
  prescription: Prescription
}) {
  const [expanded, setExpanded] = useState(false)

  return (
    <ClinicalCard
      title="Medical prescription"
      subtitle={`${prescription.hospital_name} · ${prescription.doctor_name}`}
      code={prescription.prescription_code}
      status={prescription.status}
    >
      <ClinicalFields fields={[
        {
          label: "Prescription date",
          value: formatDateTime(prescription.prescription_date),
        },
        {
          label: "Visit ID",
          value: prescription.visit_code,
        },
        {
          label: "General instructions",
          value: formatText(prescription.general_instructions),
        },
      ]} />

      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded((value) => !value)}
        className="rounded-lg border border-teal-200 bg-teal-50 px-4 py-2 text-sm font-medium text-teal-700 hover:bg-teal-100"
      >
        {expanded ? "Hide medicines" : "View medicines"}
      </button>

      {expanded && (
        <PrescriptionMedicines
          code={prescription.prescription_code}
        />
      )}
    </ClinicalCard>
  )
}

export default function Prescriptions() {
  return (
    <ClinicalPage
      title="Prescriptions"
      description="Review your prescribed medicines and recorded instructions."
      fetcher={patientApi.getPrescriptions}
      renderItem={(prescription) => (
        <PrescriptionCard
          key={prescription.prescription_code}
          prescription={prescription}
        />
      )}
    />
  )
}
