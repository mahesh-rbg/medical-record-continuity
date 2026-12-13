
import {
  AlertCircle,
  ArrowRight,
  RefreshCw,
} from "lucide-react"

import { Link } from "react-router-dom"

import { patientApi } from "@/api/patient"

import { usePatientData } from "@/hooks/use-patient-data"

import { DashboardStats } from "@/components/patient/DashboardStats"
import { RecentVisits } from "@/components/patient/RecentVisits"
import { HealthCharts } from "@/components/patient/HealthCharts"

import { LoadingState } from "@/components/shared/LoadingState"
import { ErrorState } from "@/components/shared/ErrorState"

import { formatDateTime } from "@/utils/formatters"

async function fetchDashboard(signal: AbortSignal) {
  return patientApi.getDashboard(signal)
}

async function fetchHealthTrends(signal: AbortSignal) {
  return patientApi.getHealthTrends(100, signal)
}

export default function PatientDashboard() {
  const dashboard = usePatientData(fetchDashboard)
  const trends = usePatientData(fetchHealthTrends)

  function refreshDashboard() {
    dashboard.reload()
    trends.reload()
  }

  if (dashboard.loading) {
    return (
      <LoadingState message="Loading your patient dashboard..." />
    )
  }

  if (dashboard.error || !dashboard.data) {
    return (
      <ErrorState
        message={
          dashboard.error ??
          "Dashboard information is unavailable."
        }
        onRetry={dashboard.reload}
      />
    )
  }

  const data = dashboard.data

  const overdueCount =
    data.counts.overdue_follow_ups

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="mb-1 text-sm font-medium text-teal-700">
            Your healthcare overview
          </p>

          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Welcome, {data.full_name}
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            View your medical history and continue your care
            across hospitals.
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Patient ID: {data.patient_code}
          </p>
        </div>

        <button
          type="button"
          onClick={refreshDashboard}
          className="inline-flex items-center gap-2 rounded-lg border bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>
      </section>

      {overdueCount > 0 && (
        <section className="flex flex-wrap items-center gap-3 rounded-xl border border-red-200 bg-red-50 p-4">
          <AlertCircle className="size-6 shrink-0 text-red-600" />

          <div className="min-w-0 flex-1">
            <h2 className="font-semibold text-red-900">
              Follow-up attention required
            </h2>

            <p className="mt-1 text-sm text-red-700">
              You have {overdueCount} overdue{" "}
              {overdueCount === 1 ? "follow-up" : "follow-ups"}.
              Review your recommended follow-up schedule.
            </p>
          </div>

          <Link
            to="/patient/follow-ups"
            className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700"
          >
            View follow-ups
            <ArrowRight className="size-4" />
          </Link>
        </section>
      )}

      <DashboardStats counts={data.counts} />

      {data.data_status === "empty" && (
        <div className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm text-blue-800">
          Your medical history is currently empty.
          Records will become available when your healthcare
          provider records your clinical information.
        </div>
      )}

      <RecentVisits visits={data.recent_visits} />

      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">
              Health trends
            </h2>

            <p className="text-sm text-slate-500">
              Historical measurements recorded during your visits.
            </p>
          </div>

          <Link
            to="/patient/health-trends"
            className="inline-flex items-center gap-2 text-sm font-medium text-teal-700 hover:underline"
          >
            View all trends
            <ArrowRight className="size-4" />
          </Link>
        </div>

        {trends.loading ? (
          <LoadingState message="Loading health measurements..." />
        ) : trends.error ? (
          <ErrorState
            message={trends.error}
            onRetry={trends.reload}
          />
        ) : (
          <HealthCharts
            points={trends.data?.points ?? []}
          />
        )}

        <p className="text-xs text-slate-500">
          These charts display recorded measurements and do not
          provide medical diagnoses.
        </p>
      </section>

      <p className="text-right text-xs text-slate-500">
        Last updated: {formatDateTime(data.generated_at)}
      </p>
    </div>
  )
}
