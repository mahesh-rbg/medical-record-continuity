import {
  useCallback,
  useRef,
  useState,
  type FormEvent,
} from "react"

import {
  Link,
  useParams,
  useNavigate,
} from "react-router-dom"

import axios from "axios"

import {
  Plus,
  Stethoscope,
  ArrowLeft,
  ArrowRight,
} from "lucide-react"

import { clinicalApi } from "@/api/clinical"
import { getApiError } from "@/api/client"

import {
  ConsultationAccessGuard,
} from "@/components/doctor/consultation/ConsultationAccessGuard"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import type {
  CreateVisitRequest,
} from "@/types/clinical"


const PAGE_SIZE = 10

type VisitType = NonNullable<
  CreateVisitRequest["visit_type"]
>


export default function Consultations() {

  const { grantId: rawGrantId } = useParams()

  const grantId = Number(rawGrantId)

  if (
    !rawGrantId ||
    !/^[1-9]\d*$/.test(rawGrantId) ||
    !Number.isSafeInteger(grantId)
  ) {
    return (
      <div role="alert" className="rounded-xl border p-5">
        Invalid patient access grant.
      </div>
    )
  }

  return (
    <ConsultationAccessGuard grantId={grantId}>
      {() => (
        <ConsultationList
          key={grantId}
          grantId={grantId}
        />
      )}
    </ConsultationAccessGuard>
  )
}


function ConsultationList({
  grantId,
}: {
  grantId: number
}) {

  const navigate = useNavigate()

  const [page, setPage] = useState(0)

  const [status, setStatus] = useState<
    "" | "in_progress" | "completed" | "cancelled"
  >("")

  const [showForm, setShowForm] = useState(false)

  const [visitType, setVisitType] =
    useState<VisitType>("outpatient")

  const [chiefComplaint, setChiefComplaint] =
    useState("")

  const [saving, setSaving] = useState(false)

  const [submitError, setSubmitError] =
    useState<string | null>(null)

  const [denied, setDenied] = useState(false)

  const submitting = useRef(false)

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      clinicalApi.getVisits(
        grantId,
        {
          offset: page * PAGE_SIZE,
          limit: PAGE_SIZE + 1,
          status: status || undefined,
        },
        signal,
      ),
    [grantId, page, status],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:consultations:${page}:${status}`,
    fetcher,
  )


  async function handleCreate(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault()

    if (submitting.current) return

    const complaint = chiefComplaint.trim()

    if (
      complaint.length < 3 ||
      complaint.length > 2000
    ) {
      setSubmitError(
        "Chief complaint must contain 3–2000 characters.",
      )
      return
    }

    submitting.current = true

    setSaving(true)
    setSubmitError(null)

    try {

      const visit = await clinicalApi.createVisit(
        grantId,
        {
          visit_type: visitType,
          chief_complaint: complaint,
        },
      )

      navigate(
        `/doctor/consultations/${grantId}/${visit.visit_code}`,
      )

    } catch (error) {

      const code = axios.isAxiosError(error)
        ? error.response?.status
        : undefined

      if (code === 401 || code === 403) {
        setDenied(true)
      } else {
        setSubmitError(getApiError(error))
      }

    } finally {

      submitting.current = false
      setSaving(false)
    }
  }


  if (accessDenied || denied) {

    return (
      <div role="alert" className="space-y-3 rounded-xl border p-5">

        <h2 className="font-semibold">
          Patient access unavailable
        </h2>

        <Link
          to="/doctor/verify-patient"
          className="text-sm text-primary underline"
        >
          Verify patient again
        </Link>

      </div>
    )
  }


  const visits = data?.slice(0, PAGE_SIZE) ?? []

  const hasMore = (data?.length ?? 0) > PAGE_SIZE


  return (
    <div className="space-y-5">

      <Link
        to={`/doctor/workspace/${grantId}`}
        className="inline-flex items-center gap-2 text-sm text-muted-foreground"
      >
        <ArrowLeft className="size-4" />
        Patient medical history
      </Link>

      <section className="rounded-xl border bg-card p-5">

        <div className="flex flex-wrap items-center justify-between gap-4">

          <div>

            <h1 className="flex items-center gap-2 text-xl font-semibold">
              <Stethoscope className="size-5" />
              Patient consultations
            </h1>

            <p className="mt-1 text-sm text-muted-foreground">
              Create and manage your consultations
              at the selected hospital.
            </p>

          </div>

          <button
            type="button"
            disabled={saving}
            onClick={() => setShowForm(!showForm)}
            className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
          >
            <Plus className="size-4" />
            {showForm ? "Close form" : "New consultation"}
          </button>

        </div>

      </section>

      {showForm && (

        <form
          onSubmit={handleCreate}
          className="space-y-4 rounded-xl border bg-card p-5"
        >

          <h2 className="font-semibold">
            Start a new consultation
          </h2>

          <fieldset disabled={saving} className="space-y-4">

            <label className="block space-y-2">

              <span className="text-sm font-medium">
                Visit type
              </span>

              <select
                value={visitType}
                onChange={(event) =>
                  setVisitType(event.target.value as VisitType)
                }
                className="w-full rounded-lg border bg-background p-3 text-sm"
              >
                <option value="outpatient">Outpatient</option>
                <option value="inpatient">Inpatient</option>
                <option value="emergency">Emergency</option>
                <option value="follow_up">Follow-up</option>
              </select>

            </label>

            <label className="block space-y-2">

              <span className="text-sm font-medium">
                Chief complaint *
              </span>

              <textarea
                required
                minLength={3}
                maxLength={2000}
                rows={4}
                value={chiefComplaint}
                onChange={(event) =>
                  setChiefComplaint(event.target.value)
                }
                placeholder="Enter fictional patient complaint"
                className="w-full rounded-lg border bg-background p-3 text-sm"
              />

            </label>

            <p className="text-xs text-muted-foreground">
              A new consultation creates a separate
              hospital visit. Existing records are preserved.
            </p>

            {submitError && (
              <p role="alert" className="text-sm text-red-600">
                {submitError}
              </p>
            )}

            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
            >
              {saving ? "Creating..." : "Create consultation"}
            </button>

          </fieldset>

        </form>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">

        <select
          aria-label="Filter consultations by status"
          value={status}
          onChange={(event) => {

            setStatus(
              event.target.value as typeof status,
            )

            setPage(0)
          }}
          className="rounded-lg border bg-background p-2 text-sm"
        >
          <option value="">All statuses</option>
          <option value="in_progress">In progress</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>

        <button
          type="button"
          onClick={reload}
          className="rounded-lg border px-4 py-2 text-sm"
        >
          Refresh list
        </button>

      </div>

      {loading && (
        <p role="status" className="rounded-xl border p-5">
          Loading consultations...
        </p>
      )}

      {error && (
        <p role="alert" className="rounded-xl border p-5 text-red-600">
          {error}
        </p>
      )}

      {!loading && !error && visits.length === 0 && (

        <div className="rounded-xl border bg-card p-8 text-center">

          <h3 className="font-medium">
            No consultations found
          </h3>

          <p className="mt-2 text-sm text-muted-foreground">
            Create a consultation or change the status filter.
          </p>

        </div>
      )}

      {!loading && !error && visits.map((visit) => (

        <article
          key={visit.visit_code}
          className="space-y-3 rounded-xl border bg-card p-5"
        >

          <div className="flex flex-wrap items-center justify-between gap-3">

            <div>

              <h3 className="font-semibold">
                {formatLabel(visit.visit_type)}
              </h3>

              <p className="text-xs text-muted-foreground">
                {visit.visit_code}
              </p>

            </div>

            <span className="rounded-full bg-muted px-3 py-1 text-xs font-medium">
              {formatLabel(visit.status)}
            </span>

          </div>

          <p className="whitespace-pre-wrap break-words text-sm">
            {visit.chief_complaint}
          </p>

          <p className="text-xs text-muted-foreground">
            {formatDateTime(visit.visit_date)}
            {" · "}
            {visit.hospital_name}
          </p>

          <Link
            to={`/doctor/consultations/${grantId}/${visit.visit_code}`}
            className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm"
          >
            Open consultation
            <ArrowRight className="size-4" />
          </Link>

        </article>
      ))}

      <div className="flex items-center justify-between">

        <button
          type="button"
          disabled={page === 0 || loading}
          onClick={() => setPage((value) => value - 1)}
          className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
        >
          Previous
        </button>

        <span className="text-sm">
          Page {page + 1}
        </span>

        <button
          type="button"
          disabled={!hasMore || loading}
          onClick={() => setPage((value) => value + 1)}
          className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
        >
          Next
        </button>

      </div>

    </div>
  )
}