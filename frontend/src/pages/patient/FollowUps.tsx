
import { AlertCircle } from "lucide-react"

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

export default function FollowUps() {
  return (
    <ClinicalPage
      title="Follow-ups"
      description="Track recommended clinical reviews and overdue follow-ups."
      fetcher={patientApi.getFollowUps}
      renderItem={(followUp) => (
        <ClinicalCard
          key={followUp.follow_up_code}
          title={formatLabel(followUp.follow_up_type)}
          subtitle={followUp.recommended_by_doctor_name}
          code={followUp.follow_up_code}
          status={followUp.display_status}
          details={
            <ClinicalFields fields={[
              { label: "Source visit", value: followUp.source_visit_code },
              { label: "Source hospital", value: followUp.source_hospital_name },
              { label: "Recommended at", value: formatDateTime(followUp.recommended_at) },
              { label: "Recorded status", value: formatLabel(followUp.status) },
              { label: "Completed at", value: formatDateTime(followUp.completed_at) },
              { label: "Outcome", value: formatText(followUp.outcome_summary) },
              { label: "Cancelled at", value: formatDateTime(followUp.cancelled_at) },
              { label: "Cancellation reason", value: formatText(followUp.cancellation_reason) },
            ]} />
          }
        >
          {followUp.is_overdue && (
            <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle className="size-5 shrink-0" />
              The recommended follow-up date has passed.
            </div>
          )}

          <ClinicalFields fields={[
            { label: "Reason", value: followUp.reason },
            { label: "Due date", value: formatDateTime(followUp.due_at) },
            { label: "Priority", value: formatLabel(followUp.priority) },
            { label: "Target doctor", value: formatText(followUp.target_doctor_name) },
            { label: "Target hospital", value: formatText(followUp.target_hospital_name) },
            { label: "Instructions", value: formatText(followUp.instructions) },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
