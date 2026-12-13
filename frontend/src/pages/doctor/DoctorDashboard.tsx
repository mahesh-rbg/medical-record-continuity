
import { useCallback } from "react"

import {
  UserRoundPlus,
  ShieldCheck,
  Users,
  ArrowRight,
  RefreshCw,
} from "lucide-react"

import { Link } from "react-router-dom"

import { useAuth } from "@/context/auth-context"

import { useDoctor } from "@/context/doctor-context"

import { doctorApi } from "@/api/doctor"

import {
  usePatientData,
} from "@/hooks/use-patient-data"

import {
  RequireHospital,
} from "@/components/doctor/RequireHospital"

import {
  DoctorDashboardStats,
} from "@/components/doctor/DoctorDashboardStats"

import {
  ActivePatientCard,
} from "@/components/doctor/ActivePatientCard"

import {
  LoadingState,
} from "@/components/shared/LoadingState"

import {
  ErrorState,
} from "@/components/shared/ErrorState"

import {
  EmptyState,
} from "@/components/shared/EmptyState"

import {
  formatDateTime,
} from "@/utils/formatters"


const quickActions = [
  {
    title: "Register patient",
    description:
      "Create a new fictional patient identity.",
    path: "/doctor/register-patient",
    icon: UserRoundPlus,
  },
  {
    title: "Verify patient",
    description:
      "Obtain temporary access using DOB or OTP.",
    path: "/doctor/verify-patient",
    icon: ShieldCheck,
  },
  {
    title: "Active patients",
    description:
      "Manage existing patient access grants.",
    path: "/doctor/active-patients",
    icon: Users,
  },
]


function DashboardContent({
  hospitalId,
}: {
  hospitalId: number
}) {
  const loadDashboard = useCallback(
    (signal: AbortSignal) =>
      doctorApi.getDashboard(
        hospitalId,
        signal,
      ),
    [hospitalId],
  )

  const loadActivePatients = useCallback(
    (signal: AbortSignal) =>
      doctorApi.getActivePatients(
        hospitalId,
        signal,
      ),
    [hospitalId],
  )

  const dashboard =
    usePatientData(loadDashboard)

  const activePatients =
    usePatientData(loadActivePatients)

  function refreshDashboard() {
    dashboard.reload()
    activePatients.reload()
  }

  return (
    <div className="space-y-6">

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">
            Hospital overview
          </h2>

          {dashboard.data && (
            <p className="mt-1 text-sm text-slate-500">
              {dashboard.data.hospital.hospital_name}
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={refreshDashboard}
          disabled={
            dashboard.loading ||
            activePatients.loading
          }
          className="inline-flex items-center gap-2 rounded-lg border bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100 disabled:opacity-50"
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>
      </div>

      {dashboard.loading ? (
        <LoadingState />
      ) : dashboard.error ? (
        <ErrorState
          message={dashboard.error}
          onRetry={dashboard.reload}
        />
      ) : dashboard.data ? (
        <>
          <DoctorDashboardStats
            counts={dashboard.data.counts}
          />

          <p className="text-right text-xs text-slate-500">
            Last updated:{" "}
            {formatDateTime(
              dashboard.data.generated_at,
            )}
          </p>
        </>
      ) : null}

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">
          Quick actions
        </h2>

        <div className="grid gap-4 md:grid-cols-3">
          {quickActions.map((action) => {
            const Icon = action.icon

            return (
              <Link
                key={action.path}
                to={action.path}
                className="group rounded-xl border bg-white p-5 shadow-sm transition-colors hover:border-teal-400"
              >
                <div className="flex items-center justify-between">
                  <div className="rounded-xl bg-teal-50 p-3">
                    <Icon className="size-6 text-teal-700" />
                  </div>

                  <ArrowRight className="size-4 text-slate-400 group-hover:text-teal-700" />
                </div>

                <h3 className="mt-4 font-semibold">
                  {action.title}
                </h3>

                <p className="mt-2 text-sm text-slate-500">
                  {action.description}
                </p>
              </Link>
            )
          })}
        </div>
      </section>

      <section className="space-y-4">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">
            Active patient access
          </h2>

          <Link
            to="/doctor/active-patients"
            className="text-sm font-medium text-teal-700 hover:underline"
          >
            View all
          </Link>
        </div>

        {activePatients.loading ? (
          <LoadingState />
        ) : activePatients.error ? (
          <ErrorState
            message={activePatients.error}
            onRetry={activePatients.reload}
          />
        ) : !activePatients.data?.length ? (
          <EmptyState
            title="No active patient access"
            message="Verify a patient to access their medical history."
          />
        ) : (
          <div className="grid gap-4 xl:grid-cols-2">
            {activePatients.data
              .slice(0, 4)
              .map((patient) => (
                <ActivePatientCard
                  key={patient.grant_id}
                  patient={patient}
                />
              ))}
          </div>
        )}
      </section>
    </div>
  )
}


export function DoctorDashboard() {
  const { session } = useAuth()

  const { hospitalId } = useDoctor()

  return (
    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          Doctor dashboard
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Welcome, {session.doctor?.full_name}
        </p>
      </div>

      <RequireHospital>
        {hospitalId !== null && (
          <DashboardContent
            key={hospitalId}
            hospitalId={hospitalId}
          />
        )}
      </RequireHospital>
    </div>
  )
}
