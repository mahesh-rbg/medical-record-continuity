
import { UserRound, ShieldCheck } from "lucide-react"

import { patientApi } from "@/api/patient"
import { usePatientData } from "@/hooks/use-patient-data"

import { ClinicalFields } from "@/components/shared/ClinicalCard"
import { LoadingState } from "@/components/shared/LoadingState"
import { ErrorState } from "@/components/shared/ErrorState"

import {
  formatDate,
  formatText,
} from "@/utils/formatters"

export default function PatientProfile() {
  const { data, loading, error, reload } =
    usePatientData(patientApi.getProfile)

  if (loading) return <LoadingState />

  if (error || !data) {
    return (
      <ErrorState
        message={error ?? "Profile unavailable."}
        onRetry={reload}
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">
          My profile
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Your registered personal and contact information.
        </p>
      </div>

      <section className="flex flex-wrap items-center gap-5 rounded-xl border bg-white p-6">
        <div className="rounded-full bg-teal-50 p-6">
          <UserRound className="size-12 text-teal-700" />
        </div>

        <div className="flex-1">
          <h2 className="text-xl font-bold">
            {data.full_name}
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Patient ID: {data.patient_code}
          </p>

          <p className="mt-2 inline-flex items-center gap-2 text-sm text-teal-700">
            <ShieldCheck className="size-4" />
            Registered patient
          </p>
        </div>
      </section>

      <section className="space-y-5 rounded-xl border bg-white p-6">
        <h2 className="font-semibold">
          Personal information
        </h2>

        <ClinicalFields fields={[
          { label: "Full name", value: data.full_name },
          { label: "Date of birth", value: formatDate(data.date_of_birth) },
          { label: "Age", value: `${data.age} years` },
          { label: "Gender", value: formatText(data.gender) },
          { label: "Blood group", value: formatText(data.blood_group) },
          { label: "Masked Aadhaar", value: data.masked_aadhaar },
        ]} />
      </section>

      <section className="space-y-5 rounded-xl border bg-white p-6">
        <h2 className="font-semibold">
          Contact information
        </h2>

        <ClinicalFields fields={[
          { label: "Phone number", value: formatText(data.phone_number) },
          { label: "Email", value: formatText(data.email) },
          { label: "Address", value: formatText(data.address) },
          { label: "City", value: formatText(data.city) },
          { label: "State", value: formatText(data.state) },
          { label: "Postal code", value: formatText(data.postal_code) },
        ]} />
      </section>

      <section className="space-y-5 rounded-xl border bg-white p-6">
        <h2 className="font-semibold">
          Emergency contact
        </h2>

        <ClinicalFields fields={[
          {
            label: "Contact name",
            value: formatText(data.emergency_contact_name),
          },
          {
            label: "Contact number",
            value: formatText(data.emergency_contact_phone),
          },
        ]} />
      </section>

      <p className="text-xs text-slate-500">
        Registered on {formatDate(data.created_at)}
        {" · "}
        Last updated {formatDate(data.updated_at)}
      </p>
    </div>
  )
}
