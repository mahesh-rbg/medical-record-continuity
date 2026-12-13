
import type { ReactNode } from "react"

import { Building2 } from "lucide-react"

import {
  useDoctor,
} from "@/context/doctor-context"

export function RequireHospital({
  children,
}: {
  children: ReactNode
}) {
  const { hospitalId } = useDoctor()

  if (hospitalId === null) {
    return (
      <section className="rounded-xl border border-dashed bg-white px-6 py-14 text-center">

        <div className="mx-auto mb-4 flex size-14 items-center justify-center rounded-full bg-teal-50">
          <Building2 className="size-7 text-teal-700" />
        </div>

        <h2 className="text-lg font-semibold">
          Select a working hospital
        </h2>

        <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
          Choose an authorized hospital using the
          hospital selector above to continue.
        </p>
      </section>
    )
  }

  return (
    <div key={hospitalId}>
      {children}
    </div>
  )
}
