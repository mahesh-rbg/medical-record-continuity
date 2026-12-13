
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

export default function Appointments() {
  return (
    <ClinicalPage
      title="Appointments"
      description="Review your scheduled, completed and missed appointments."
      fetcher={patientApi.getAppointments}
      renderItem={(appointment) => (
        <ClinicalCard
          key={appointment.appointment_code}
          title={appointment.appointment_reason}
          subtitle={`${appointment.hospital_name} · ${appointment.doctor_name}`}
          code={appointment.appointment_code}
          status={appointment.status}
          details={
            <ClinicalFields fields={[
              { label: "Confirmed at", value: formatDateTime(appointment.confirmed_at) },
              { label: "Checked in", value: formatDateTime(appointment.checked_in_at) },
              { label: "Completed at", value: formatDateTime(appointment.completed_at) },
              { label: "Cancelled at", value: formatDateTime(appointment.cancelled_at) },
              { label: "Cancellation reason", value: formatText(appointment.cancellation_reason) },
              { label: "Notes", value: formatText(appointment.notes) },
            ]} />
          }
        >
          <ClinicalFields fields={[
            {
              label: "Scheduled start",
              value: formatDateTime(appointment.scheduled_start_at),
            },
            {
              label: "Scheduled end",
              value: formatDateTime(appointment.scheduled_end_at),
            },
            {
              label: "Appointment type",
              value: formatLabel(appointment.appointment_type),
            },
          ]} />
        </ClinicalCard>
      )}
    />
  )
}
