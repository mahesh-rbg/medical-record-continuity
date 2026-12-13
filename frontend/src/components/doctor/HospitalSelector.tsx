
import {
  Building2,
  ShieldCheck,
  AlertCircle,
} from "lucide-react"

import {
  useDoctor,
} from "@/context/doctor-context"

export function HospitalSelector() {
  const {
    hospitals,
    selectedHospital,
    hospitalId,
    selectHospital,
  } = useDoctor()

  return (
    <section className="rounded-xl border bg-white p-4 shadow-sm sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">

        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-teal-50 p-3">
            <Building2 className="size-6 text-teal-700" />
          </div>

          <div>
            <h2 className="font-semibold">
              Hospital context
            </h2>

            <p className="mt-1 text-xs text-slate-500">
              Select your authorized working hospital.
            </p>

            {selectedHospital && (
              <div className="mt-2 flex items-center gap-1.5 text-xs font-medium text-teal-700">
                <ShieldCheck className="size-4" />
                Authorized hospital
              </div>
            )}
          </div>
        </div>

        <div className="w-full sm:max-w-sm">
          <label
            htmlFor="doctor-hospital"
            className="mb-1.5 block text-xs font-medium text-slate-600"
          >
            Working hospital
          </label>

          <select
            id="doctor-hospital"
            value={hospitalId ?? ""}
            disabled={hospitals.length === 0}
            onChange={(event) =>
              selectHospital(
                event.target.value
                  ? Number(event.target.value)
                  : null,
              )
            }
            className="w-full rounded-lg border bg-white px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-teal-500 disabled:bg-slate-100"
          >
            <option value="">
              Select authorized hospital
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

          {selectedHospital && (
            <p className="mt-2 text-xs text-slate-500">
              {selectedHospital.hospital_code}

              {selectedHospital.department &&
                ` · ${selectedHospital.department}`}
            </p>
          )}
        </div>
      </div>

      {hospitals.length === 0 && (
        <div
          role="alert"
          className="mt-4 flex items-center gap-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-800"
        >
          <AlertCircle className="size-4 shrink-0" />
          No active hospital affiliations are available.
        </div>
      )}
    </section>
  )
}
