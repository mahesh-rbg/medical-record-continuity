
import { useState } from "react";

import {
  Building2,
  ShieldCheck,
  UserRoundSearch,
  ClipboardPlus,
  FileText,
  ArrowRightLeft,
  CalendarDays,
  ClipboardCheck,
} from "lucide-react";

import { DashboardLayout } from "@/layouts/DashboardLayout";
import { useAuth } from "@/context/auth-context";

const modules = [
  { name: "Verify patient", icon: UserRoundSearch },
  { name: "Create hospital visit", icon: ClipboardPlus },
  { name: "Medical history", icon: FileText },
  { name: "Referrals", icon: ArrowRightLeft },
  { name: "Appointments", icon: CalendarDays },
  { name: "Follow-ups", icon: ClipboardCheck },
];

export function DoctorDashboard() {
  const { session, hospitals } = useAuth();

  const [hospitalId, setHospitalId] =
    useState<number | null>(null);

  const selectedHospital = hospitals.find(
    (hospital) =>
      hospital.hospital_id === hospitalId,
  );

  return (
    <DashboardLayout>
      <h2 className="text-3xl font-bold">
        Doctor dashboard
      </h2>

      <p className="mt-2 text-slate-600">
        Welcome, {session.doctor?.full_name}
      </p>

      <div className="my-6 grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border bg-white p-6">
          <p className="text-sm text-slate-500">
            Doctor ID
          </p>

          <p className="mt-1 text-xl font-semibold">
            {session.doctor?.doctor_code}
          </p>

          <p className="mt-2 text-sm text-slate-600">
            {session.doctor?.specialization}
          </p>

          <div className="mt-3 flex items-center gap-2 text-sm text-emerald-600">
            <ShieldCheck className="size-4" />
            Verified doctor
          </div>
        </div>

        <div className="rounded-xl border bg-white p-6">
          <div className="mb-3 flex items-center gap-2">
            <Building2 className="size-5 text-emerald-600" />

            <h3 className="font-semibold">
              Select hospital
            </h3>
          </div>

          <label
            htmlFor="hospital"
            className="sr-only"
          >
            Authorized hospital
          </label>

          <select
            id="hospital"
            value={
              selectedHospital?.hospital_id ?? ""
            }
            onChange={(event) =>
              setHospitalId(
                event.target.value
                  ? Number(event.target.value)
                  : null,
              )
            }
            className="w-full rounded-lg border bg-white p-3 text-sm"
          >
            <option value="">
              Choose authorized hospital
            </option>

            {hospitals.map((hospital) => (
              <option
                key={hospital.hospital_id}
                value={hospital.hospital_id}
              >
                {hospital.hospital_name}
              </option>
            ))}
          </select>

          <p className="mt-3 text-sm text-slate-500">
            {selectedHospital
              ? `Selected: ${selectedHospital.hospital_name}`
              : "Select a hospital before verifying patients."}
          </p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {modules.map(({ name, icon: Icon }) => (
          <div
            key={name}
            className="rounded-xl border bg-white p-6"
          >
            <Icon className="mb-4 size-8 text-emerald-600" />

            <h3 className="font-semibold">
              {name}
            </h3>

            <p className="mt-2 text-xs text-slate-500">
              Module pending implementation
            </p>
          </div>
        ))}
      </div>
    </DashboardLayout>
  );
}
