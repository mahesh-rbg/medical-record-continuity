
import { patientApi } from "@/api/patient"
import { ClinicalPage } from "@/components/shared/ClinicalPage"
import { StatusBadge } from "@/components/shared/StatusBadge"

import {
  ClinicalCard,
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import {
  formatDateTime,
  formatText,
  formatLabel,
} from "@/utils/formatters"

export default function LabReports() {
  return (
    <ClinicalPage
      title="Laboratory reports"
      description="View completed laboratory investigations and recorded results."
      fetcher={patientApi.getLabReports}
      renderItem={(report) => (
        <ClinicalCard
          key={report.report_code}
          title={report.test_name}
          subtitle={`${report.hospital_name} · ${report.doctor_name}`}
          code={report.report_code}
          status={report.status}
          details={
            <ClinicalFields fields={[
              { label: "Visit ID", value: report.visit_code },
              { label: "Test category", value: formatText(report.test_category) },
              { label: "Laboratory", value: formatText(report.laboratory_name) },
              { label: "Specimen", value: formatText(report.specimen_type) },
              { label: "Clinical reason", value: formatText(report.clinical_reason) },
              { label: "Priority", value: formatLabel(report.priority) },
              { label: "Ordered at", value: formatDateTime(report.ordered_at) },
              { label: "Sample collected", value: formatDateTime(report.sample_collected_at) },
              { label: "Findings", value: formatText(report.findings) },
              { label: "Interpretation", value: formatText(report.interpretation) },
              { label: "Notes", value: formatText(report.notes) },
            ]} />
          }
        >
          <div className="rounded-xl border bg-slate-50 p-4">
            <p className="text-xs font-medium text-slate-500">
              Recorded result
            </p>

            <p className="mt-2 text-xl font-bold">
              {formatText(report.result_value)}
              {report.result_value && report.result_unit
                ? ` ${report.result_unit}`
                : ""}
            </p>

            <p className="mt-2 text-sm text-slate-500">
              Reference range: {formatText(report.reference_range)}
            </p>

            {report.result_flag && (
              <div className="mt-3">
                <StatusBadge status={report.result_flag} />
              </div>
            )}
          </div>

          <ClinicalFields fields={[
            {
              label: "Reported at",
              value: formatDateTime(report.reported_at),
            },
            {
              label: "Laboratory",
              value: formatText(report.laboratory_name),
            },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
