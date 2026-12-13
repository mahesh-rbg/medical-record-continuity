
import { patientApi } from "@/api/patient"
import { ClinicalPage } from "@/components/shared/ClinicalPage"
import { StatusBadge } from "@/components/shared/StatusBadge"

import {
  ClinicalCard,
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import {
  formatDate,
  formatDateTime,
  formatLabel,
  formatText,
} from "@/utils/formatters"

export default function Allergies() {
  return (
    <ClinicalPage
      title="Allergies"
      description="Recorded allergy information. An empty history does not mean that no allergies exist."
      fetcher={patientApi.getAllergies}
      renderItem={(allergy, index) => (
        <ClinicalCard
          key={`${allergy.allergen}-${allergy.recorded_at}-${index}`}
          title={allergy.allergen}
          subtitle={formatLabel(allergy.allergy_type)}
          status={allergy.status}
          details={
            <ClinicalFields fields={[
              { label: "Onset date", value: formatDate(allergy.onset_date) },
              { label: "Recorded by", value: allergy.recorded_by_doctor_name },
              { label: "Recorded at", value: formatDateTime(allergy.recorded_at) },
              { label: "Notes", value: formatText(allergy.notes) },
            ]} />
          }
        >
          <ClinicalFields fields={[
            {
              label: "Severity",
              value: <StatusBadge status={allergy.severity} />,
            },
            {
              label: "Reaction",
              value: formatText(allergy.reaction),
            },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
