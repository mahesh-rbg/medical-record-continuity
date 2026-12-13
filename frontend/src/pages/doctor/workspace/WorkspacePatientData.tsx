
import {
  useCallback,
  useEffect,
} from "react"

import {
  patientWorkspaceApi,
} from "@/api/patient-workspace"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  WorkspaceRecord,
} from "@/components/doctor/WorkspaceRecord"

import {
  HealthCharts,
} from "@/components/patient/HealthCharts"

import {
  formStyles,
} from "@/components/doctor/form-styles"

interface PatientDataProps {
  grantId: number
  onAccessDenied: () => void
}

export function WorkspacePatientProfile({
  grantId,
  onAccessDenied,
}: PatientDataProps) {
  const fetcher = useCallback(
    (signal: AbortSignal) =>
      patientWorkspaceApi.getProfile(
        grantId,
        signal,
      ),
    [grantId],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:profile`,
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
        Loading patient profile...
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
    <div className="space-y-5">

      <div>
        <h2 className="text-xl font-semibold">
          Patient profile
        </h2>

        <p className="mt-1 text-sm text-slate-500">
          Registered identity and contact information.
        </p>
      </div>

      <WorkspaceRecord
        record={data}
        title={data.full_name}
      />

    </div>
  )
}

export function WorkspaceHealthTrends({
  grantId,
  onAccessDenied,
}: PatientDataProps) {
  const fetcher = useCallback(
    (signal: AbortSignal) =>
      patientWorkspaceApi.getHealthTrends(
        grantId,
        100,
        signal,
      ),
    [grantId],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:health-trends`,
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
        Loading health measurements...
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
    <div className="space-y-5">

      <div>
        <h2 className="text-xl font-semibold">
          Health trends
        </h2>

        <p className="mt-1 text-sm text-slate-500">
          Historical measurements across hospital visits.
        </p>
      </div>

      <div className={formStyles.card}>

        <p className="text-sm text-slate-500">
          Measurement entries returned
        </p>

        <p className="mt-2 text-3xl font-bold">
          {data.measurement_count}
        </p>

        <p className="mt-2 text-xs text-slate-500">
          Showing up to 100 recent measurement entries.
          Missing values are not replaced with zero.
        </p>

      </div>

      <HealthCharts
        points={data.points}
        expanded={true}
      />

    </div>
  )
}
