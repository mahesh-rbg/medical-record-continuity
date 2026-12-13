
import { ShieldAlert, ArrowLeft } from "lucide-react"

import { Link } from "react-router-dom"

import { formStyles } from "./form-styles"

export function WorkspaceAccessDenied({
  message = "Patient access is unavailable, expired or revoked.",
}: {
  message?: string
}) {
  return (
    <section className="rounded-xl border bg-white p-8 text-center shadow-sm">

      <ShieldAlert className="mx-auto mb-4 size-14 text-amber-600" />

      <h2 className="text-xl font-bold">
        Patient access unavailable
      </h2>

      <p className="mx-auto mt-3 max-w-lg text-sm text-slate-500">
        {message}
      </p>

      <p className="mt-2 text-sm text-slate-500">
        Verify the patient again to establish
        authorized access.
      </p>

      <div className="mt-6 flex flex-wrap justify-center gap-3">

        <Link
          to="/doctor/active-patients"
          className={formStyles.secondaryButton}
        >
          <ArrowLeft className="size-4" />
          Active patients
        </Link>

        <Link
          to="/doctor/verify-patient"
          className={formStyles.primaryButton}
        >
          Verify patient
        </Link>

      </div>
    </section>
  )
}
