
import type { ReactNode } from "react"
import { ChevronDown } from "lucide-react"

import { StatusBadge } from "@/components/shared/StatusBadge"

interface ClinicalCardProps {
  title: string
  subtitle?: string
  code?: string
  status?: string | null
  children: ReactNode
  details?: ReactNode
}

export function ClinicalCard({
  title,
  subtitle,
  code,
  status,
  children,
  details,
}: ClinicalCardProps) {
  return (
    <article className="overflow-hidden rounded-xl border bg-white shadow-sm">
      <div className="space-y-4 p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">
              {title}
            </h2>

            {subtitle && (
              <p className="mt-1 text-sm text-slate-500">
                {subtitle}
              </p>
            )}

            {code && (
              <p className="mt-1 text-xs text-slate-400">
                {code}
              </p>
            )}
          </div>

          {status && <StatusBadge status={status} />}
        </div>

        {children}
      </div>

      {details && (
        <details className="group border-t">
          <summary className="flex cursor-pointer list-none items-center justify-between bg-slate-50 px-5 py-3 text-sm font-medium text-teal-700 hover:bg-slate-100">
            View additional details

            <ChevronDown className="size-4 transition-transform group-open:rotate-180" />
          </summary>

          <div className="p-5">
            {details}
          </div>
        </details>
      )}
    </article>
  )
}

export function ClinicalFields({
  fields,
}: {
  fields: {
    label: string
    value: ReactNode
  }[]
}) {
  return (
    <dl className="grid grid-cols-1 gap-x-6 gap-y-4 sm:grid-cols-2 xl:grid-cols-3">
      {fields.map((field) => (
        <div key={field.label} className="min-w-0">
          <dt className="mb-1 text-xs font-medium text-slate-500">
            {field.label}
          </dt>

          <dd className="whitespace-pre-wrap break-words text-sm text-slate-800">
            {field.value ?? "Not recorded"}
          </dd>
        </div>
      ))}
    </dl>
  )
}
