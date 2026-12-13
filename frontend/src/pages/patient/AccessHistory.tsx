
import { patientApi } from "@/api/patient"
import { ClinicalPage } from "@/components/shared/ClinicalPage"

import {
  ClinicalCard,
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import {
  formatDateTime,
  formatLabel,
  formatText,
} from "@/utils/formatters"

const actionLabels: Record<string, string> = {
  patient_access_granted: "Patient access authorized",
  patient_access_revoked: "Patient access revoked",
  medical_record_viewed: "Medical record viewed",
  medical_record_created: "Medical record created",
  medical_record_updated: "Medical record updated",
  medical_record_finalized: "Medical record finalized",
  medical_record_amended: "Medical record amended",
  medical_record_archived: "Medical record archived",
}

export default function AccessHistory() {
  return (
    <ClinicalPage
      title="Access history"
      description="Review recorded doctor authorization and medical record activity."
      fetcher={patientApi.getAccessHistory}
      renderItem={(event, index) => (
        <ClinicalCard
          key={`${event.occurred_at}-${event.action}-${index}`}
          title={
            actionLabels[event.action] ??
            formatLabel(event.action)
          }
          subtitle={event.doctor_name}
          status={event.outcome}
        >
          <ClinicalFields fields={[
            {
              label: "Doctor",
              value: event.doctor_name,
            },
            {
              label: "Hospital",
              value: formatText(event.hospital_name),
            },
            {
              label: "Event date",
              value: formatDateTime(event.occurred_at),
            },
            {
              label: "Verification method",
              value: event.verification_method
                ? event.verification_method.toUpperCase()
                : "Not applicable",
            },
          ]} />

          {event.action === "patient_access_granted" && (
            <p className="text-xs text-slate-500">
              Authorization was granted. This event alone does
              not establish that a medical record was viewed.
            </p>
          )}
        </ClinicalCard>
      )}
    />
  )
}
