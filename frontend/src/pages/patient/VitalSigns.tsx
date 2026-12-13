
import { patientApi } from "@/api/patient"
import { ClinicalPage } from "@/components/shared/ClinicalPage"

import {
  ClinicalCard,
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import {
  formatDateTime,
  formatMeasurement,
  formatText,
} from "@/utils/formatters"

export default function VitalSigns() {
  return (
    <ClinicalPage
      title="Vital signs"
      description="Measurements recorded by healthcare providers during your visits."
      fetcher={patientApi.getVitalSigns}
      renderItem={(vital, index) => (
        <ClinicalCard
          key={`${vital.visit_code}-${vital.measured_at}-${index}`}
          title={formatDateTime(vital.measured_at)}
          subtitle={`${vital.hospital_name} · ${vital.doctor_name}`}
          code={vital.visit_code}
          details={
            <ClinicalFields fields={[
              {
                label: "Blood glucose",
                value: formatMeasurement(vital.blood_glucose_mg_dl, "mg/dL"),
              },
              {
                label: "Pain score",
                value: formatMeasurement(vital.pain_score, "/ 10"),
              },
              {
                label: "Notes",
                value: formatText(vital.notes),
              },
            ]} />
          }
        >
          <ClinicalFields fields={[
            {
              label: "Height",
              value: formatMeasurement(vital.height_cm, "cm"),
            },
            {
              label: "Weight",
              value: formatMeasurement(vital.weight_kg, "kg"),
            },
            {
              label: "BMI",
              value: formatMeasurement(vital.bmi, "kg/m²"),
            },
            {
              label: "Temperature",
              value: formatMeasurement(vital.temperature_c, "°C"),
            },
            {
              label: "Systolic blood pressure",
              value: formatMeasurement(vital.systolic_bp, "mmHg"),
            },
            {
              label: "Diastolic blood pressure",
              value: formatMeasurement(vital.diastolic_bp, "mmHg"),
            },
            {
              label: "Pulse rate",
              value: formatMeasurement(vital.pulse_rate, "bpm"),
            },
            {
              label: "Oxygen saturation",
              value: formatMeasurement(vital.spo2_percent, "%"),
            },
            {
              label: "Respiratory rate",
              value: formatMeasurement(vital.respiratory_rate, "breaths/min"),
            },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
