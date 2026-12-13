
import { patientApi } from "@/api/patient"
import { ClinicalPage } from "@/components/shared/ClinicalPage"

import {
  ClinicalCard,
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import {
  formatDateTime,
  formatText,
} from "@/utils/formatters"

export default function MedicalRecords() {
  return (
    <ClinicalPage
      title="Medical records"
      description="View finalized diagnoses, treatment plans and clinical reports."
      fetcher={patientApi.getMedicalRecords}
      renderItem={(record) => (
        <ClinicalCard
          key={record.record_code}
          title={formatText(record.final_diagnosis)}
          subtitle={`${record.hospital_name} · ${record.doctor_name}`}
          code={record.record_code}
          status={record.status}
          details={
            <ClinicalFields fields={[
              { label: "Visit ID", value: record.visit_code },
              { label: "Symptoms", value: formatText(record.symptoms) },
              { label: "Symptom duration", value: formatText(record.symptom_duration) },
              { label: "Medical history", value: formatText(record.medical_history) },
              { label: "Allergy summary", value: formatText(record.allergy_summary) },
              { label: "Current medications", value: formatText(record.current_medications) },
              { label: "Physical examination", value: formatText(record.physical_examination) },
              { label: "Provisional diagnosis", value: formatText(record.provisional_diagnosis) },
              { label: "Diagnosis code", value: formatText(record.diagnosis_code) },
              { label: "Clinical notes", value: formatText(record.clinical_notes) },
              { label: "Finalized at", value: formatDateTime(record.finalized_at) },
              { label: "Record version", value: record.version_number },
            ]} />
          }
        >
          <ClinicalFields fields={[
            {
              label: "Visit date",
              value: formatDateTime(record.visit_date),
            },
            {
              label: "Treatment plan",
              value: formatText(record.treatment_plan),
            },
            {
              label: "Patient instructions",
              value: formatText(record.patient_instructions),
            },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
