
import { useCallback, useState } from "react"
import type { ReactNode } from "react"

import {
  ChevronLeft,
  ChevronRight,
  RefreshCw,
} from "lucide-react"

import { usePatientData } from "@/hooks/use-patient-data"
import { LoadingState } from "@/components/shared/LoadingState"
import { ErrorState } from "@/components/shared/ErrorState"
import { EmptyState } from "@/components/shared/EmptyState"

interface ClinicalPageProps<T> {
  title: string
  description: string
  fetcher: (
    params: { offset: number; limit: number },
    signal: AbortSignal,
  ) => Promise<T[]>
  renderItem: (item: T, index: number) => ReactNode
}

export function ClinicalPage<T>({
  title,
  description,
  fetcher,
  renderItem,
}: ClinicalPageProps<T>) {
  const [page, setPage] = useState(0)
  const limit = 10

  const loadRecords = useCallback(
    (signal: AbortSignal) =>
      fetcher(
        { offset: page * limit, limit },
        signal,
      ),
    [fetcher, page],
  )

  const { data, loading, error, reload } =
    usePatientData(loadRecords)

  const records = data ?? []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            {title}
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            {description}
          </p>
        </div>

        <button
          type="button"
          onClick={reload}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg border bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100 disabled:opacity-50"
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message={error}
          onRetry={reload}
        />
      ) : records.length === 0 ? (
        <EmptyState
          title="No records available"
          message={
            page > 0
              ? "There are no more records on this page."
              : "Your recorded information will appear here."
          }
        />
      ) : (
        <div className="space-y-4">
          {records.map(renderItem)}
        </div>
      )}

      <div className="flex items-center justify-between rounded-xl border bg-white p-4">
        <button
          type="button"
          disabled={page === 0 || loading}
          onClick={() => setPage((p) => p - 1)}
          className="inline-flex items-center gap-1 rounded-lg border px-3 py-2 text-sm hover:bg-slate-50 disabled:opacity-40"
        >
          <ChevronLeft className="size-4" />
          Previous
        </button>

        <span className="text-sm text-slate-500">
          Page {page + 1}
        </span>

        <button
          type="button"
          disabled={loading || !!error || records.length < limit}
          onClick={() => setPage((p) => p + 1)}
          className="inline-flex items-center gap-1 rounded-lg border px-3 py-2 text-sm hover:bg-slate-50 disabled:opacity-40"
        >
          Next
          <ChevronRight className="size-4" />
        </button>
      </div>
    </div>
  )
}
