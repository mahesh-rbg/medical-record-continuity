
import {
  useCallback,
  useEffect,
  useState,
} from "react"

import {
  ChevronLeft,
  ChevronRight,
  FileText,
  RefreshCw,
  ArrowLeft,
} from "lucide-react"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  WorkspaceRecord,
} from "@/components/doctor/WorkspaceRecord"

import {
  formStyles,
} from "@/components/doctor/form-styles"

import {
  workspaceModules,
} from "./workspace-modules"

import type {
  WorkspaceModule,
} from "./workspace-modules"

const PAGE_SIZE = 10

interface HistoryProps {
  grantId: number
  moduleKey: string
  onAccessDenied: () => void
}

function getField(
  record: object,
  field?: string,
): string | null {
  if (!field) return null

  const value = (
    record as Record<string, unknown>
  )[field]

  return typeof value === "string" && value
    ? value
    : null
}

function RecordDetail({
  grantId,
  code,
  config,
  onBack,
  onAccessDenied,
}: {
  grantId: number
  code: string
  config: WorkspaceModule
  onBack: () => void
  onAccessDenied: () => void
}) {
  const fetcher = useCallback(
    (signal: AbortSignal) => {
      if (!config.fetchDetail) {
        return Promise.reject(
          new Error("Record details are unavailable."),
        )
      }

      return config.fetchDetail(
        grantId,
        code,
        signal,
      )
    },
    [grantId, code, config],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:detail:${code}`,
    fetcher,
  )

  useEffect(() => {
    if (accessDenied) {
      onAccessDenied()
    }
  }, [accessDenied, onAccessDenied])

  if (accessDenied) return null

  return (
    <div className="space-y-4">

      <button
        type="button"
        onClick={onBack}
        className={formStyles.secondaryButton}
      >
        <ArrowLeft className="size-4" />
        Back to history
      </button>

      {loading && (
        <div className={formStyles.card}>
          Loading record details...
        </div>
      )}

      {error && (
        <div className={formStyles.error}>
          <p>{error}</p>

          <button
            type="button"
            onClick={reload}
            className="mt-3 underline"
          >
            Retry
          </button>
        </div>
      )}

      {data && (
        <WorkspaceRecord
          record={data}
          title={code}
        />
      )}

    </div>
  )
}

function HistoryContent({
  grantId,
  moduleKey,
  config,
  onAccessDenied,
}: HistoryProps & {
  config: WorkspaceModule
}) {
  const [page, setPage] = useState(0)

  const [selectedCode, setSelectedCode] =
    useState<string | null>(null)

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      config.fetchList(
        grantId,
        {
          offset: page * PAGE_SIZE,
          limit: PAGE_SIZE,
        },
        signal,
      ),
    [grantId, page, config],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${moduleKey}:${page}`,
    fetcher,
  )

  useEffect(() => {
    if (accessDenied) {
      onAccessDenied()
    }
  }, [accessDenied, onAccessDenied])

  if (accessDenied) return null

  if (selectedCode) {
    return (
      <RecordDetail
        key={selectedCode}
        grantId={grantId}
        code={selectedCode}
        config={config}
        onBack={() => setSelectedCode(null)}
        onAccessDenied={onAccessDenied}
      />
    )
  }

  return (
    <div className="space-y-5">

      <div className="flex flex-wrap items-start justify-between gap-3">

        <div>
          <h2 className="text-xl font-semibold">
            {config.title}
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            {config.description}
          </p>
        </div>

        <button
          type="button"
          disabled={loading}
          onClick={reload}
          className={formStyles.secondaryButton}
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>

      </div>

      {loading && (
        <div className={formStyles.card}>
          Loading clinical history...
        </div>
      )}

      {error && (
        <div className={formStyles.error}>
          <p>{error}</p>

          <button
            type="button"
            onClick={reload}
            className="mt-3 underline"
          >
            Retry
          </button>
        </div>
      )}

      {data && data.length === 0 && (
        <section className={`${formStyles.card} text-center`}>

          <FileText className="mx-auto mb-3 size-10 text-slate-400" />

          <h3 className="font-semibold">
            No records available
          </h3>

          <p className="mt-2 text-sm text-slate-500">
            No entries were returned for this page.
          </p>

        </section>
      )}

      {data?.map((record, index) => {
        const code = getField(
          record,
          config.codeField,
        )

        const title = getField(
          record,
          config.titleField,
        )

        return (
          <WorkspaceRecord
            key={code ?? `${page}-${index}`}
            record={record}
            title={title ?? `${config.title} ${index + 1}`}
          >
            {config.fetchDetail && code && (
              <button
                type="button"
                onClick={() => setSelectedCode(code)}
                className={formStyles.secondaryButton}
              >
                <FileText className="size-4" />
                View full details
              </button>
            )}
          </WorkspaceRecord>
        )
      })}

      {data && (
        <div className="flex items-center justify-between gap-3 rounded-xl border bg-white p-4">

          <button
            type="button"
            disabled={page === 0}
            onClick={() =>
              setPage((previous) => previous - 1)
            }
            className={formStyles.secondaryButton}
          >
            <ChevronLeft className="size-4" />
            Previous
          </button>

          <span className="text-sm text-slate-500">
            Page {page + 1}
          </span>

          <button
            type="button"
            disabled={data.length < PAGE_SIZE}
            onClick={() =>
              setPage((previous) => previous + 1)
            }
            className={formStyles.secondaryButton}
          >
            Next
            <ChevronRight className="size-4" />
          </button>

        </div>
      )}

    </div>
  )
}

export function WorkspaceClinicalHistory(
  props: HistoryProps,
) {
  const config = workspaceModules[props.moduleKey]

  if (!config) {
    return (
      <div className={formStyles.error}>
        Unknown clinical history module.
      </div>
    )
  }

  return (
    <HistoryContent
      key={`${props.grantId}:${props.moduleKey}`}
      {...props}
      config={config}
    />
  )
}
