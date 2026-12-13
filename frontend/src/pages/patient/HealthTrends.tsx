
import { useCallback, useState } from "react"

import { patientApi } from "@/api/patient"
import { usePatientData } from "@/hooks/use-patient-data"

import { HealthCharts } from "@/components/patient/HealthCharts"
import { LoadingState } from "@/components/shared/LoadingState"
import { ErrorState } from "@/components/shared/ErrorState"

export default function HealthTrends() {
  const [limit, setLimit] = useState(100)

  const fetchTrends = useCallback(
    (signal: AbortSignal) =>
      patientApi.getHealthTrends(limit, signal),
    [limit],
  )

  const { data, loading, error, reload } =
    usePatientData(fetchTrends)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">
            Health trends
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Review your historical health measurements.
          </p>
        </div>

        <label className="flex items-center gap-3 text-sm">
          Measurements

          <select
            value={limit}
            onChange={(event) =>
              setLimit(Number(event.target.value))
            }
            className="rounded-lg border bg-white px-3 py-2"
          >
            <option value={20}>Latest 20</option>
            <option value={50}>Latest 50</option>
            <option value={100}>Latest 100</option>
            <option value={500}>Latest 500</option>
          </select>
        </label>
      </div>

      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message={error}
          onRetry={reload}
        />
      ) : (
        <>
          <p className="text-sm text-slate-500">
            Showing {data?.measurement_count ?? 0} recorded
            measurements.
          </p>

          <HealthCharts
            points={data?.points ?? []}
            expanded
          />
        </>
      )}

      <div className="rounded-xl border bg-white p-4 text-sm text-slate-600">
        Missing measurements are not treated as zero.
        These charts are historical records, not automated
        medical assessments.
      </div>
    </div>
  )
}
