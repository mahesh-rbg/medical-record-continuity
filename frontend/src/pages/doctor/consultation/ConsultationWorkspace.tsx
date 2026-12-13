import { ConsultationAppointments } from "@/components/doctor/consultation/ConsultationAppointments"
import {
  ConsultationCare,
} from "@/components/doctor/consultation/ConsultationCare"

import {
  useCallback,
  useState,
} from "react"

import {
  Link,
  Navigate,
  Route,
  Routes,
  useParams,
} from "react-router-dom"

import axios from "axios"
import { useLocation } from "react-router-dom"
import { clinicalApi } from "@/api/clinical"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  ConsultationAccessGuard,
} from "@/components/doctor/consultation/ConsultationAccessGuard"

import {
  ConsultationHeader,
} from "@/components/doctor/consultation/ConsultationHeader"

import {
  ConsultationNavigation,
} from "@/components/doctor/consultation/ConsultationNavigation"

import {
  VisitManagement,
} from "@/components/doctor/consultation/VisitManagement"

import {
  ConsultationVitals,
} from "@/components/doctor/consultation/ConsultationVitals"

import {
  ConsultationMedicalRecord,
} from "@/components/doctor/consultation/ConsultationMedicalRecord"

import {
  ConsultationRecordVersions,
} from "@/components/doctor/consultation/ConsultationRecordVersions"

import {
  ConsultationPrescriptions,
} from "@/components/doctor/consultation/ConsultationPrescriptions"

import {
  ConsultationLabReports,
} from "@/components/doctor/consultation/ConsultationLabReports"

import {
  ConsultationCompletion,
} from "@/components/doctor/consultation/ConsultationCompletion"

export default function ConsultationWorkspace() {

  const {
    grantId: rawGrantId,
    visitCode,
  } = useParams()

  const grantId = Number(rawGrantId)

  if (
    !rawGrantId ||
    !/^[1-9]\d*$/.test(rawGrantId) ||
    !Number.isSafeInteger(grantId) ||
    !visitCode ||
    !/^[A-Za-z0-9]{1,30}$/.test(visitCode)
  ) {

    return (
      <div
        role="alert"
        className="rounded-xl border p-5"
      >
        Invalid consultation identifier.
      </div>
    )
  }

  return (
    <ConsultationAccessGuard grantId={grantId}>

      {(grant) => (

        <ConsultationContent
          key={`${grantId}:${visitCode}`}
          grantId={grantId}
          visitCode={visitCode}
          hospitalId={grant.hospital_id}
          patientCode={grant.patient_code}
        />

      )}

    </ConsultationAccessGuard>
  )
}

function ConsultationContent({
  grantId,
  visitCode,
  hospitalId,
  patientCode,
}: {
  grantId: number
  visitCode: string
  hospitalId: number
  patientCode: string
}) {

  const location = useLocation()

  const [invalidated, setInvalidated] =
    useState(false)

  const invalidateAccess = useCallback(() => {

    setInvalidated(true)

  }, [])

  const fetcher = useCallback(
    async (signal: AbortSignal) => {
      const visit = await clinicalApi.getVisit(
        grantId,
        visitCode,
        signal,
      )

      if (visit.status === "cancelled") {
        return { visit, recordLocked: true }
      }

      try {
        const record = await clinicalApi.getMedicalRecord(
          grantId,
          visitCode,
          signal,
        )

        return {
          visit,
          recordLocked:
            record.status !== "draft" ||
            record.is_archived,
        }
      } catch (error) {
        if (
          axios.isAxiosError(error) &&
          error.response?.status === 404
        ) {
          return { visit, recordLocked: false }
        }

        throw error
      }
    },
    [grantId, visitCode],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${visitCode}:consultation:${location.pathname}`,
    fetcher,
  )

  if (accessDenied || invalidated) {

    return (
      <div
        role="alert"
        className="space-y-4 rounded-xl border bg-card p-5"
      >

        <h2 className="font-semibold">
          Consultation access unavailable
        </h2>

        <p className="text-sm text-muted-foreground">
          The server no longer authorizes this
          consultation. Verify the patient again
          before continuing.
        </p>

        <div className="flex flex-wrap gap-3">

          <Link
            to="/doctor/active-patients"
            className="rounded-lg border px-4 py-2 text-sm"
          >
            Active patients
          </Link>

          <Link
            to="/doctor/verify-patient"
            className="rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground"
          >
            Verify patient again
          </Link>

        </div>

      </div>
    )
  }

  if (loading) {

    return (
      <div
        role="status"
        className="rounded-xl border p-5"
      >
        Loading consultation...
      </div>
    )
  }

  if (error) {

    return (
      <div
        role="alert"
        className="space-y-3 rounded-xl border p-5"
      >

        <p className="text-red-600">
          {error}
        </p>

        <button
          type="button"
          onClick={reload}
          className="rounded-lg border px-4 py-2 text-sm"
        >
          Retry
        </button>

      </div>
    )
  }

  if (!data) return null

  const { visit, recordLocked } = data

  if (
    visit.hospital_id !== hospitalId ||
    visit.patient_code !== patientCode ||
    visit.visit_code !== visitCode
  ) {

    return (
      <div
        role="alert"
        className="rounded-xl border p-5"
      >
        Consultation context does not match
        the authorized patient access.
      </div>
    )
  }

  return (
    <div className="min-w-0 space-y-5">

      <ConsultationHeader
        grantId={grantId}
        visit={visit}
        onRefresh={reload}
      />

      {visit.status === "cancelled" ? (

        <section className="space-y-3 rounded-xl border bg-card p-5">

          <h2 className="font-semibold">
            Cancelled consultation
          </h2>

          <p className="text-sm">
            {visit.cancellation_reason ??
              "No reason recorded"}
          </p>

          <p className="text-sm text-muted-foreground">
            This consultation is closed.
            No further clinical entries are permitted.
          </p>

        </section>

      ) : (

        <>

          <ConsultationNavigation
            grantId={grantId}
            visitCode={visitCode}
          />

          {recordLocked && visit.status === "in_progress" && (
            <div className="rounded-lg border bg-muted p-4 text-sm">
              The medical record is finalized or locked.
              New clinical entries are restricted.
              Existing laboratory investigations and permitted
              record amendments remain available.
            </div>
          )}

          <Routes>

            <Route
              path="appointments"
              element={
                <ConsultationAppointments
                  grantId={grantId}
                  onAccessDenied={invalidateAccess}
                />
              }
            />

            <Route
              path="referrals"
              element={
                <ConsultationCare
                  key="referrals"
                  grantId={grantId}
                  visit={visit}
                  mode="referrals"
                  onAccessDenied={invalidateAccess}
                />
              }
            />

            <Route
              path="follow-ups"
              element={
                <ConsultationCare
                  key="follow-ups"
                  grantId={grantId}
                  visit={visit}
                  mode="follow-ups"
                  onAccessDenied={invalidateAccess}
                />
              }
            />


            <Route
              index
              element={
                <VisitManagement
                  grantId={grantId}
                  visit={visit}
                  recordLocked={recordLocked}
                  onChanged={reload}
                  onAccessDenied={invalidateAccess}
                />
              }
            />

            <Route
              path="vitals"
              element={
                <ConsultationVitals
                  grantId={grantId}
                  visit={visit}
                  recordLocked={recordLocked}
                  onAccessDenied={invalidateAccess}
                />
              }
            />

            <Route
              path="medical-record"
              element={
                <ConsultationMedicalRecord
                  grantId={grantId}
                  visit={visit}
                  onAccessDenied={invalidateAccess}
                />
              }
            />

            <Route
  path="prescriptions"
  element={
    <ConsultationPrescriptions
      grantId={grantId}
      visit={visit}
                  recordLocked={recordLocked}
      onAccessDenied={invalidateAccess}
    />
  }
/>

            <Route
              path="lab-reports"
              element={
                <ConsultationLabReports
                  grantId={grantId}
                  visit={visit}
                  recordLocked={recordLocked}
                  onAccessDenied={invalidateAccess}
                />
              }
            />
                  

            <Route
              path="versions"
              element={
                <ConsultationRecordVersions
                  grantId={grantId}
                  visit={visit}
                  onAccessDenied={invalidateAccess}
                />
              }
            />

           <Route
  path="completion"
  element={
    <ConsultationCompletion
      grantId={grantId}
      visit={visit}
      onChanged={reload}
      onAccessDenied={invalidateAccess}
    />
  }
/>

            <Route
              path="*"
              element={
                <Navigate
                  to={`/doctor/consultations/${grantId}/${visitCode}`}
                  replace
                />
              }
            />

          </Routes>

        </>
      )}

      <footer className="rounded-lg border p-4 text-center text-xs text-muted-foreground">

        Fictional academic medical data.
        Clinical operations are subject to server-side
        authorization and audit logging.

      </footer>

    </div>
  )
}
