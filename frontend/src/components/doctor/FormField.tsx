
import type { ReactNode } from "react"

import { formStyles } from "./form-styles"

interface FormFieldProps {
  label: string
  htmlFor: string
  required?: boolean
  hint?: string
  children: ReactNode
}

export function FormField({
  label,
  htmlFor,
  required = false,
  hint,
  children,
}: FormFieldProps) {
  return (
    <div className="min-w-0">

      <label
        htmlFor={htmlFor}
        className={formStyles.label}
      >
        {label}

        {required && (
          <span className="ml-1 text-red-600">
            *
          </span>
        )}
      </label>

      {children}

      {hint && (
        <p className="mt-1.5 text-xs text-slate-500">
          {hint}
        </p>
      )}
    </div>
  )
}
