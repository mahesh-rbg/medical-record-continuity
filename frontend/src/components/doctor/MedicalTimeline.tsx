
import {
  useCallback,
  useEffect,
  useState,
} from "react"

import {
  Hospital,
  FileText,
  Pill,
  FlaskConical,
  CalendarDays,
  ArrowRightLeft,
  CalendarClock,
  Activity,
  ShieldAlert,
  History,
  ChevronLeft,
  ChevronRight,
} from "lucide-react"

import {
  patientWorkspaceApi,
} from "@/api/patient-workspace"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"



import { formStyles } from "./form-styles"

const PAGE_SIZE = 20

const eventIcons = {
  hospital_visit: Hospital,
  medical_record: FileText,
  prescription: Pill,
  lab_report: FlaskConical,
  appointment: CalendarDays,
  referral: ArrowRightLeft,
  follow_up: CalendarClock,
  vital_sign: Activity,
  allergy: ShieldAlert,
}

export function MedicalTimeline({
  grantId,
  onAccessDenied,
}: {
  grantId: number
  onAccessDenied: () => void
}) {
  const [page, setPage] = useState(0)

  const fetcher = useCallback(
  (signal: AbortSignal) =>
    patientWorkspaceApi.getTimeline(
      grantId,
      {
        offset: page * PAGE_SIZE,
        limit: PAGE_SIZE,
      },
      signal,
    ),
  [grantId, page],
)

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:timeline:${page}`,
    fetcher,
  )

 useEffect(() => {
  if (accessDenied) {
    onAccessDenied()
  }
}, [accessDenied, onAccessDenied])

if (accessDenied) return null

  if (loading) {
    return (
      <div className={formStyles.card}>
        Loading medical timeline...
      </div>
    )
  }

  if (error) {
    return (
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
    )
  }

  if (!data) return null

  return (
    <section className={formStyles.card}>

      <div className="mb-6 flex items-start gap-3">
        <History className="mt-1 size-6 text-teal-700" />

        <div>
          <h2 className="text-lg font-semibold">
            Medical timeline
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Clinical events across hospitals,
            ordered from newest to oldest.
          </p>
        </div>
      </div>

      {data.events.length === 0 ? (
        <p className="rounded-lg bg-slate-50 p-8 text-center text-sm text-slate-500">
          No medical events are available on this page.
        </p>
      ) : (
        <div className="space-y-0">

          {data.events.map((event, index) => {
            const Icon =
              eventIcons[
                event.event_type as keyof typeof eventIcons
              ] ?? History

            return (
              <article
                key={`${event.event_type}-${event.event_code ?? index}-${event.occurred_at}`}
                className="relative flex gap-4 pb-7"
              >
                {index < data.events.length - 1 && (
                  <div className="absolute bottom-0 left-5 top-10 w-px bg-slate-200" />
                )}

                <div className="z-10 flex size-10 shrink-0 items-center justify-center rounded-full border border-teal-200 bg-teal-50">
                  <Icon className="size-5 text-teal-700" />
                </div>

                <div className="min-w-0 flex-1 rounded-xl border p-4">

                  <div className="flex flex-wrap items-center justify-between gap-2">

                    <span className="rounded-full bg-teal-50 px-2.5 py-1 text-xs font-medium text-teal-800">
                      {formatLabel(event.event_type)}
                    </span>

                    <time className="text-xs text-slate-500">
                      {formatDateTime(event.occurred_at)}
                    </time>

                  </div>

                  <h3 className="mt-3 break-words font-semibold">
                    {event.title}
                  </h3>

                  {event.description && (
                    <p className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-600">
                      {event.description}
                    </p>
                  )}

                  <div className="mt-4 grid gap-3 border-t pt-3 text-xs sm:grid-cols-2">

                    <div>
                      <p className="text-slate-500">
                        Hospital
                      </p>

                      <p className="mt-1 font-medium">
                        {event.hospital_name ?? "Not recorded"}
                      </p>
                    </div>

                    <div>
                      <p className="text-slate-500">
                        Doctor
                      </p>

                      <p className="mt-1 font-medium">
                        {event.doctor_name ?? "Not recorded"}
                      </p>
                    </div>

                    {event.event_code && (
                      <div>
                        <p className="text-slate-500">
                          Reference
                        </p>

                        <p className="mt-1 break-all font-medium">
                          {event.event_code}
                        </p>
                      </div>
                    )}

                    {event.status && (
                      <div>
                        <p className="text-slate-500">
                          Status
                        </p>

                        <p className="mt-1 font-medium">
                          {formatLabel(event.status)}
                        </p>
                      </div>
                    )}

                  </div>
                </div>
              </article>
            )
          })}
        </div>
      )}

      <div className="flex items-center justify-between gap-3 border-t pt-5">

        <button
          type="button"
          disabled={page === 0}
          onClick={() => setPage((previous) => previous - 1)}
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
          disabled={!data.has_more}
          onClick={() => setPage((previous) => previous + 1)}
          className={formStyles.secondaryButton}
        >
          Next
          <ChevronRight className="size-4" />
        </button>

      </div>
    </section>
  )
}
