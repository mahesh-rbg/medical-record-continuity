
import {
  Stethoscope,
  ShieldCheck,
  Building2,
} from "lucide-react"

import { doctorApi } from "@/api/doctor"

import {
  usePatientData,
} from "@/hooks/use-patient-data"

import {
  LoadingState,
} from "@/components/shared/LoadingState"

import {
  ErrorState,
} from "@/components/shared/ErrorState"

import {
  EmptyState,
} from "@/components/shared/EmptyState"

import {
  ClinicalFields,
} from "@/components/shared/ClinicalCard"

import {
  formatDateTime,
} from "@/utils/formatters"


export default function DoctorProfile() {
  const profile =
    usePatientData(doctorApi.getProfile)

  const hospitals =
    usePatientData(doctorApi.getHospitals)

  return (
    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          My profile
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Professional identity and authorized hospital affiliations.
        </p>
      </div>

      {profile.loading ? (
        <LoadingState />
      ) : profile.error ? (
        <ErrorState
          message={profile.error}
          onRetry={profile.reload}
        />
      ) : profile.data ? (
        <section className="rounded-xl border bg-white p-6 shadow-sm">

          <div className="mb-6 flex flex-wrap items-center gap-4 border-b pb-6">
            <div className="rounded-full bg-teal-50 p-5">
              <Stethoscope className="size-9 text-teal-700" />
            </div>

            <div className="flex-1">
              <h2 className="text-xl font-bold">
                {profile.data.full_name}
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                {profile.data.specialization}
              </p>

              {profile.data.is_verified && (
                <div className="mt-2 flex items-center gap-1.5 text-xs font-medium text-teal-700">
                  <ShieldCheck className="size-4" />
                  Verified doctor
                </div>
              )}
            </div>
          </div>

          <ClinicalFields
            fields={[
              {
                label: "Doctor ID",
                value: profile.data.doctor_code,
              },
              {
                label: "Registration number",
                value:
                  profile.data.registration_number,
              },
              {
                label: "Specialization",
                value:
                  profile.data.specialization,
              },
              {
                label: "Qualification",
                value: profile.data.qualification,
              },
              {
                label: "Phone number",
                value: profile.data.phone_number,
              },
              {
                label: "Email",
                value: profile.data.email,
              },
              {
                label: "Account status",
                value: profile.data.is_active
                  ? "Active"
                  : "Inactive",
              },
              {
                label: "Registered at",
                value: formatDateTime(
                  profile.data.created_at,
                ),
              },
              {
                label: "Last updated",
                value: formatDateTime(
                  profile.data.updated_at,
                ),
              },
            ]}
          />
        </section>
      ) : null}

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">
          Authorized hospitals
        </h2>

        {hospitals.loading ? (
          <LoadingState />
        ) : hospitals.error ? (
          <ErrorState
            message={hospitals.error}
            onRetry={hospitals.reload}
          />
        ) : !hospitals.data?.length ? (
          <EmptyState
            title="No authorized hospitals"
            message="No active hospital affiliations were found."
          />
        ) : (
          <div className="grid gap-4 xl:grid-cols-2">
            {hospitals.data.map((hospital) => (
              <article
                key={hospital.hospital_id}
                className="rounded-xl border bg-white p-5 shadow-sm"
              >
                <div className="mb-5 flex items-center gap-3">
                  <div className="rounded-xl bg-teal-50 p-3">
                    <Building2 className="size-6 text-teal-700" />
                  </div>

                  <div>
                    <h3 className="font-semibold">
                      {hospital.hospital_name}
                    </h3>

                    <p className="text-xs text-slate-500">
                      {hospital.hospital_code}
                    </p>
                  </div>
                </div>

                <ClinicalFields
                  fields={[
                    {
                      label: "Hospital type",
                      value: hospital.hospital_type,
                    },
                    {
                      label: "Department",
                      value: hospital.department,
                    },
                    {
                      label: "Designation",
                      value: hospital.designation,
                    },
                    {
                      label: "Address",
                      value: hospital.address,
                    },
                    {
                      label: "City",
                      value: hospital.city,
                    },
                    {
                      label: "State",
                      value: hospital.state,
                    },
                    {
                      label: "Postal code",
                      value: hospital.postal_code,
                    },
                    {
                      label: "Phone",
                      value: hospital.phone_number,
                    },
                    {
                      label: "Email",
                      value: hospital.email,
                    },
                  ]}
                />
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
