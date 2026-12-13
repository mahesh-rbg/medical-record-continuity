
import {
  useCallback,
  useEffect,
  useState,
} from "react"

import axios from "axios"

import {
  Navigate,
  Route,
  Routes,
  useParams,
  useLocation,
} from "react-router-dom"

import {
  patientWorkspaceApi,
} from "@/api/patient-workspace"



import {
  useDoctor,
} from "@/context/doctor-context"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  useAccessCountdown,
} from "@/hooks/use-access-countdown"

import {
  WorkspaceAccessDenied,
} from "@/components/doctor/WorkspaceAccessDenied"

import {
  WorkspaceHeader,
} from "@/components/doctor/WorkspaceHeader"

import {
  WorkspaceNavigation,
} from "@/components/doctor/WorkspaceNavigation"

import {
  MedicalTimeline,
} from "@/components/doctor/MedicalTimeline"

import {
  formStyles,
} from "@/components/doctor/form-styles"

import {
  WorkspaceOverview,
} from "./WorkspaceOverview"

import {
  WorkspaceClinicalHistory,
} from "./WorkspaceClinicalHistory"

import {
  WorkspacePatientProfile,
  WorkspaceHealthTrends,
} from "./WorkspacePatientData"

import {
  workspaceModules,
} from "./workspace-modules"

const ACCESS_CHECK_INTERVAL = 15000

function WorkspaceContent({
  grantId,
  hospitalId,
}: {
  grantId: number
  hospitalId: number
}) {
  const location = useLocation()

  const [invalidated, setInvalidated] =
    useState(false)

  const [validationError, setValidationError] =
    useState<string | null>(null)

  const [contentRevision, setContentRevision] =
    useState(0)

  const invalidateWorkspace = useCallback(() => {
    setInvalidated(true)
  }, [])

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      patientWorkspaceApi.getOverview(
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
    `${grantId}:${hospitalId}:overview`,
    fetcher,
  )

  const expiresAt = data?.access.expires_at ?? null

  const countdown = useAccessCountdown(
    expiresAt,
  )

  const grantHospitalId =
    data?.access.hospital_id ?? null

  const hospitalMismatch =
    grantHospitalId !== null &&
    grantHospitalId !== hospitalId

  const shouldValidate =
    data !== null &&
    !invalidated &&
    !accessDenied &&
    !hospitalMismatch &&
    !countdown.isExpired

  useEffect(() => {
    if (!shouldValidate) return

    const controller = new AbortController()

    let checking = false

    async function validateAccess() {
      if (
        checking ||
        controller.signal.aborted
      ) {
        return
      }

      checking = true

      try {
        const response =
          await patientWorkspaceApi.getOverview(
            grantId,
            controller.signal,
          )

        if (controller.signal.aborted) return

        if (
          response.access.grant_id !== grantId ||
          response.access.hospital_id !== hospitalId ||
          response.access.remaining_seconds <= 0
        ) {
          invalidateWorkspace()
          return
        }

        setValidationError(null)
      } catch (error) {
        if (controller.signal.aborted) return

        const status = axios.isAxiosError(error)
          ? error.response?.status
          : undefined

        if (status === 401 || status === 403) {
          invalidateWorkspace()
          return
        }

        setValidationError(
          "Unable to revalidate patient access. Clinical information is temporarily hidden.",
        )
      } finally {
        checking = false
      }
    }

    const interval = window.setInterval(
      () => void validateAccess(),
      ACCESS_CHECK_INTERVAL,
    )

    function handleVisibilityChange() {
      if (
        document.visibilityState === "visible"
      ) {
        void validateAccess()
      }
    }

    document.addEventListener(
      "visibilitychange",
      handleVisibilityChange,
    )

    window.addEventListener(
      "focus",
      handleVisibilityChange,
    )

    return () => {
      controller.abort()

      window.clearInterval(interval)

      document.removeEventListener(
        "visibilitychange",
        handleVisibilityChange,
      )

      window.removeEventListener(
        "focus",
        handleVisibilityChange,
      )
    }
  }, [
    grantId,
    hospitalId,
    shouldValidate,
    invalidateWorkspace,
  ])

  function refreshWorkspace() {
    setValidationError(null)

    setContentRevision(
      (previous) => previous + 1,
    )

    reload()
  }

  if (invalidated || accessDenied) {
    return (
      <WorkspaceAccessDenied
        message="The server no longer authorizes access to this patient workspace."
      />
    )
  }

  if (hospitalMismatch) {
    return (
      <WorkspaceAccessDenied
        message="This patient access grant belongs to a different hospital. Select the original authorized hospital or verify the patient again."
      />
    )
  }

  if (
    expiresAt !== null &&
    countdown.isExpired
  ) {
    return (
      <WorkspaceAccessDenied
        message="Your temporary patient access has expired."
      />
    )
  }

  if (loading) {
    return (
      <div className={formStyles.card}>
        Validating patient access...
      </div>
    )
  }

  if (error) {
    return (
      <div className={formStyles.error}>

        <p>{error}</p>

        <button
          type="button"
          onClick={refreshWorkspace}
          className="mt-3 underline"
        >
          Retry workspace
        </button>

      </div>
    )
  }

  if (validationError) {
    return (
      <div className={formStyles.notice}>

        <p>{validationError}</p>

        <button
          type="button"
          onClick={refreshWorkspace}
          className="mt-3 underline"
        >
          Revalidate access
        </button>

      </div>
    )
  }

  if (!data) return null

  if (
    data.access.grant_id !== grantId ||
    data.access.remaining_seconds <= 0
  ) {
    return <WorkspaceAccessDenied />
  }

  return (
    <div className="min-w-0 space-y-6">

      <WorkspaceHeader
        workspace={data}
        onRefresh={refreshWorkspace}
      />

      <WorkspaceNavigation grantId={grantId} />

      <section
        key={`${location.pathname}:${contentRevision}`}
        className="min-w-0"
      >
        <Routes>

          <Route
            index
            element={
              <WorkspaceOverview
                workspace={data}
              />
            }
          />

          <Route
            path="timeline"
            element={
              <MedicalTimeline
                grantId={grantId}
                onAccessDenied={
                  invalidateWorkspace
                }
              />
            }
          />

          <Route
            path="profile"
            element={
              <WorkspacePatientProfile
                grantId={grantId}
                onAccessDenied={
                  invalidateWorkspace
                }
              />
            }
          />

          <Route
            path="health-trends"
            element={
              <WorkspaceHealthTrends
                grantId={grantId}
                onAccessDenied={
                  invalidateWorkspace
                }
              />
            }
          />

          {Object.keys(workspaceModules).map(
            (moduleKey) => (
              <Route
                key={moduleKey}
                path={moduleKey}
                element={
                  <WorkspaceClinicalHistory
                    grantId={grantId}
                    moduleKey={moduleKey}
                    onAccessDenied={
                      invalidateWorkspace
                    }
                  />
                }
              />
            ),
          )}

          <Route
            path="*"
            element={
              <Navigate
                to={`/doctor/workspace/${grantId}`}
                replace
              />
            }
          />

        </Routes>
      </section>

      <footer className="rounded-lg border bg-slate-50 p-4 text-center text-xs text-slate-500">
        Fictional academic medical data.
        Authorized clinical access is recorded
        by the backend audit system.
      </footer>

    </div>
  )
}

export default function PatientWorkspace() {
  const { grantId: rawGrantId } = useParams()

  const { hospitalId } = useDoctor()

  const grantId = Number(rawGrantId)

  if (
    !rawGrantId ||
    !/^[1-9]\d*$/.test(rawGrantId) ||
    !Number.isSafeInteger(grantId) ||
    grantId <= 0
  ) {
    return (
      <WorkspaceAccessDenied
        message="Invalid patient access grant identifier."
      />
    )
  }

  if (hospitalId === null) {
    return (
      <WorkspaceAccessDenied
        message="Select an authorized hospital before opening the patient workspace."
      />
    )
  }

  return (
    <WorkspaceContent
      key={`${grantId}:${hospitalId}`}
      grantId={grantId}
      hospitalId={hospitalId}
    />
  )
}
