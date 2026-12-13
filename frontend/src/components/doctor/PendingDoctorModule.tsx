
import { Construction } from "lucide-react"

import { Link } from "react-router-dom"

export function PendingDoctorModule({
  title,
}: {
  title: string
}) {
  return (
    <section className="rounded-xl border bg-white p-10 text-center shadow-sm">

      <Construction className="mx-auto mb-4 size-10 text-slate-400" />

      <h1 className="text-xl font-semibold">
        {title}
      </h1>

      <p className="mt-2 text-sm text-slate-500">
        This interface is currently under implementation.
      </p>

      <Link
        to="/doctor/dashboard"
        className="mt-5 inline-block rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white"
      >
        Return to dashboard
      </Link>
    </section>
  )
}
