
import { ArrowRight } from "lucide-react"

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

export default function Referrals() {
  return (
    <ClinicalPage
      title="Referrals"
      description="Track your referrals between doctors and healthcare facilities."
      fetcher={patientApi.getReferrals}
      renderItem={(referral) => (
        <ClinicalCard
          key={referral.referral_code}
          title={`${referral.target_specialization} referral`}
          code={referral.referral_code}
          status={referral.status}
          details={
            <ClinicalFields fields={[
              { label: "Source visit", value: referral.source_visit_code },
              { label: "Clinical summary", value: formatText(referral.clinical_summary) },
              { label: "Accepted at", value: formatDateTime(referral.accepted_at) },
              { label: "Completed at", value: formatDateTime(referral.completed_at) },
              { label: "Outcome", value: formatText(referral.outcome_summary) },
              { label: "Closure reason", value: formatText(referral.closure_reason) },
            ]} />
          }
        >
          <div className="flex flex-col items-stretch gap-3 md:flex-row md:items-center">
            <div className="flex-1 rounded-xl border bg-slate-50 p-4">
              <p className="text-xs text-slate-500">
                Referring provider
              </p>

              <p className="mt-2 font-semibold">
                {referral.source_hospital_name}
              </p>

              <p className="mt-1 text-sm text-slate-600">
                {referral.referred_by_doctor_name}
              </p>
            </div>

            <ArrowRight className="mx-auto size-5 rotate-90 text-teal-600 md:rotate-0" />

            <div className="flex-1 rounded-xl border border-teal-200 bg-teal-50 p-4">
              <p className="text-xs text-teal-700">
                Destination provider
              </p>

              <p className="mt-2 font-semibold">
                {referral.target_hospital_name ?? "Hospital not assigned"}
              </p>

              <p className="mt-1 text-sm text-slate-600">
                {referral.target_doctor_name ?? "Doctor not assigned"}
              </p>
            </div>
          </div>

          <ClinicalFields fields={[
            { label: "Referral reason", value: referral.referral_reason },
            { label: "Priority", value: formatLabel(referral.priority) },
            { label: "Referred at", value: formatDateTime(referral.referred_at) },
            { label: "Recommended by", value: formatDateTime(referral.recommended_by) },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
