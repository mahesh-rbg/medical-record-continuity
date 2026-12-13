import {
  CheckCircle2,
  CircleAlert,
  Clock,
} from "lucide-react"

import type {
  ConsultationReadiness,
} from "./consultation-readiness"

import {
  ClinicalDetails,
} from "./ClinicalFormControls"

import {
  formatLabel,
  formatDateTime,
} from "@/utils/formatters"

interface Props {
  readiness: ConsultationReadiness
}

function Requirement({
  label,
  satisfied,
}: {
  label: string
  satisfied: boolean
}) {
  return (
    <div className="flex items-center gap-3 rounded-lg border p-3">

      {satisfied ? (
        <CheckCircle2
          className="size-5 shrink-0 text-green-600"
        />
      ) : (
        <CircleAlert
          className="size-5 shrink-0 text-amber-600"
        />
      )}

      <div>
        <p className="text-sm font-medium">
          {label}
        </p>

        <p className="text-xs text-muted-foreground">
          {satisfied
            ? "Requirement satisfied"
            : "Action required"}
        </p>
      </div>

    </div>
  )
}

export function ConsultationReadinessSummary({
  readiness,
}: Props) {

  const record = readiness.record

  const finalized =
    record?.status === "finalized" ||
    record?.status === "amended"

  return (
    <div className="space-y-5">

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <h2 className="text-lg font-semibold">
          Consultation readiness
        </h2>

        <p className="text-sm text-muted-foreground">
          Review all mandatory requirements before
          finalizing or completing this consultation.
        </p>

        <div className="grid gap-3 sm:grid-cols-2">

          <Requirement
            label="Medical record exists"
            satisfied={record !== null}
          />

          <Requirement
            label="Medical record is not archived"
            satisfied={
              record !== null &&
              !record.is_archived
            }
          />

          <Requirement
            label="Final diagnosis recorded"
            satisfied={readiness.diagnosisRecorded}
          />

          <Requirement
            label="Treatment plan recorded"
            satisfied={readiness.treatmentPlanRecorded}
          />

          <Requirement
            label="No draft prescriptions"
            satisfied={
              readiness.draftPrescriptionCount === 0
            }
          />

          <Requirement
            label="Medical record finalized"
            satisfied={finalized}
          />

        </div>
      </section>

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <h2 className="font-semibold">
          Medical record summary
        </h2>

        {record ? (
          <ClinicalDetails
            fields={[
              {
                label: "Record code",
                value: record.record_code,
              },
              {
                label: "Status",
                value: formatLabel(record.status),
              },
              {
                label: "Version",
                value: record.version_number,
              },
              {
                label: "Final diagnosis",
                value: record.final_diagnosis,
              },
              {
                label: "Treatment plan",
                value: record.treatment_plan,
              },
              {
                label: "Finalized at",
                value: record.finalized_at
                  ? formatDateTime(record.finalized_at)
                  : null,
              },
            ]}
          />
        ) : (
          <p className="text-sm text-muted-foreground">
            No medical record has been created.
          </p>
        )}

      </section>

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <h2 className="font-semibold">
          Prescription summary
        </h2>

        <ClinicalDetails
          fields={[
            {
              label: "Total prescriptions",
              value: readiness.prescriptionCount,
            },
            {
              label: "Draft",
              value: readiness.draftPrescriptionCount,
            },
            {
              label: "Issued",
              value: readiness.issuedPrescriptionCount,
            },
            {
              label: "Cancelled",
              value: readiness.cancelledPrescriptionCount,
            },
          ]}
        />

        {readiness.draftPrescriptionCount > 0 && (
          <div className="space-y-2 rounded-lg border border-amber-500/40 p-4">

            <div className="flex items-center gap-2">
              <CircleAlert className="size-4 text-amber-600" />

              <p className="text-sm font-medium">
                Outstanding draft prescriptions
              </p>
            </div>

            <p className="text-sm text-muted-foreground">
              Review these prescriptions and issue or
              cancel them as clinically appropriate.
            </p>

            <ul className="list-inside list-disc space-y-1 text-sm">
              {readiness.draftPrescriptionCodes.map(
                (code) => (
                  <li key={code}>{code}</li>
                ),
              )}
            </ul>

          </div>
        )}

      </section>

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <h2 className="font-semibold">
          Laboratory investigation summary
        </h2>

        <ClinicalDetails
          fields={[
            {
              label: "Total investigations",
              value: readiness.labReportCount,
            },
            {
              label: "Pending",
              value: readiness.pendingLabCount,
            },
            {
              label: "Completed",
              value: readiness.completedLabCount,
            },
            {
              label: "Cancelled",
              value: readiness.cancelledLabCount,
            },
          ]}
        />

        {readiness.pendingLabCount > 0 && (
          <div className="space-y-2 rounded-lg border border-amber-500/40 p-4">

            <div className="flex items-center gap-2">
              <Clock className="size-4 text-amber-600" />

              <p className="text-sm font-medium">
                Pending laboratory investigations
              </p>
            </div>

            <p className="text-sm text-muted-foreground">
              These investigations do not automatically
              block consultation completion.
              Outstanding results still require review
              and appropriate follow-up.
            </p>

            <ul className="list-inside list-disc space-y-1 text-sm">
              {readiness.pendingLabCodes.map(
                (code) => (
                  <li key={code}>{code}</li>
                ),
              )}
            </ul>

          </div>
        )}

      </section>

    </div>
  )
}
