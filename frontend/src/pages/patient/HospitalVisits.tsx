
import { patientApi } from "@/api/patient"
import { ClinicalPage } from "@/components/shared/ClinicalPage"

import {
  ClinicalCard,
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

export default function HospitalVisits() {
  return (
    <ClinicalPage
      title="Hospital visits"
      description="Your consultation history across hospitals and doctors."
      fetcher={patientApi.getVisits}
      renderItem={(visit) => (
        <ClinicalCard
          key={visit.visit_code}
          title={visit.hospital_name}
          subtitle={visit.doctor_name}
          code={visit.visit_code}
          status={visit.status}
          details={
            <ClinicalFields fields={[
              {
                label: "Visit type",
                value: formatLabel(visit.visit_type),
              },
              {
                label: "Completed at",
                value: formatDateTime(visit.completed_at),
              },
            ]} />
          }
        >
          <ClinicalFields fields={[
            {
              label: "Visit date",
              value: formatDateTime(visit.visit_date),
            },
            {
              label: "Chief complaint",
              value: visit.chief_complaint,
            },
            {
              label: "Visit type",
              value: formatLabel(visit.visit_type),
            },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
