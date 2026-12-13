import { lazy, Suspense } from "react"

import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom"

import { AuthProvider } from "@/context/AuthProvider"
import { ProtectedRoute } from "@/routes/ProtectedRoute"

import { HomePage } from "@/pages/HomePage"
import { PatientLogin } from "@/pages/auth/PatientLogin"
import { DoctorLogin } from "@/pages/auth/DoctorLogin"

import { LoadingState } from "@/components/shared/LoadingState"


// ==================================================
// PATIENT PORTAL
// ==================================================

const PatientDashboardLayout = lazy(
  () => import("@/layouts/PatientDashboardLayout"),
)

const PatientDashboard = lazy(
  () => import("@/pages/patient/PatientDashboard"),
)

const PatientProfile = lazy(
  () => import("@/pages/patient/PatientProfile"),
)

const HospitalVisits = lazy(
  () => import("@/pages/patient/HospitalVisits"),
)

const MedicalRecords = lazy(
  () => import("@/pages/patient/MedicalRecords"),
)

const Prescriptions = lazy(
  () => import("@/pages/patient/Prescriptions"),
)

const LabReports = lazy(
  () => import("@/pages/patient/LabReports"),
)

const Appointments = lazy(
  () => import("@/pages/patient/Appointments"),
)

const Referrals = lazy(
  () => import("@/pages/patient/Referrals"),
)

const FollowUps = lazy(
  () => import("@/pages/patient/FollowUps"),
)

const VitalSigns = lazy(
  () => import("@/pages/patient/VitalSigns"),
)

const HealthTrends = lazy(
  () => import("@/pages/patient/HealthTrends"),
)

const Allergies = lazy(
  () => import("@/pages/patient/Allergies"),
)

const AccessHistory = lazy(
  () => import("@/pages/patient/AccessHistory"),
)


// ==================================================
// DOCTOR PORTAL
// ==================================================

const DoctorDashboardLayout = lazy(
  () => import("@/layouts/DoctorDashboardLayout"),
)

const DoctorDashboard = lazy(
  () =>
    import("@/pages/doctor/DoctorDashboard").then(
      (module) => ({
        default: module.DoctorDashboard,
      }),
    ),
)

const DoctorProfile = lazy(
  () => import("@/pages/doctor/DoctorProfile"),
)

const ActivePatients = lazy(
  () => import("@/pages/doctor/ActivePatients"),
)

const RegisterPatient = lazy(
  () => import("@/pages/doctor/RegisterPatient"),
)

const VerifyPatient = lazy(
  () => import("@/pages/doctor/VerifyPatient"),
)

const PatientWorkspace = lazy(
  () =>
    import(
      "@/pages/doctor/workspace/PatientWorkspace"
    ),
)


// ==================================================
// DOCTOR CONSULTATION MODULE
// ==================================================

const Consultations = lazy(
  () =>
    import(
      "@/pages/doctor/consultation/Consultations"
    ),
)

const ConsultationWorkspace = lazy(
  () =>
    import(
      "@/pages/doctor/consultation/ConsultationWorkspace"
    ),
)


// ==================================================
// APPLICATION ROUTES
// ==================================================

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Suspense
          fallback={
            <LoadingState message="Loading page..." />
          }
        >
          <Routes>

            {/* ======================================
                PUBLIC ROUTES
            ====================================== */}

            <Route
              path="/"
              element={<HomePage />}
            />

            <Route
              path="/patient/login"
              element={<PatientLogin />}
            />

            <Route
              path="/doctor/login"
              element={<DoctorLogin />}
            />


            {/* ======================================
                PATIENT PORTAL
            ====================================== */}

            <Route
              element={<ProtectedRoute role="patient" />}
            >
              <Route
                path="/patient"
                element={<PatientDashboardLayout />}
              >
                <Route
                  index
                  element={
                    <Navigate to="dashboard" replace />
                  }
                />

                <Route
                  path="dashboard"
                  element={<PatientDashboard />}
                />

                <Route
                  path="profile"
                  element={<PatientProfile />}
                />

                <Route
                  path="visits"
                  element={<HospitalVisits />}
                />

                <Route
                  path="medical-records"
                  element={<MedicalRecords />}
                />

                <Route
                  path="prescriptions"
                  element={<Prescriptions />}
                />

                <Route
                  path="lab-reports"
                  element={<LabReports />}
                />

                <Route
                  path="appointments"
                  element={<Appointments />}
                />

                <Route
                  path="referrals"
                  element={<Referrals />}
                />

                <Route
                  path="follow-ups"
                  element={<FollowUps />}
                />

                <Route
                  path="vital-signs"
                  element={<VitalSigns />}
                />

                <Route
                  path="health-trends"
                  element={<HealthTrends />}
                />

                <Route
                  path="allergies"
                  element={<Allergies />}
                />

                <Route
                  path="access-history"
                  element={<AccessHistory />}
                />

                {/* Patient fallback */}

                <Route
                  path="*"
                  element={
                    <Navigate
                      to="/patient/dashboard"
                      replace
                    />
                  }
                />
              </Route>
            </Route>


            {/* ======================================
                DOCTOR PORTAL
            ====================================== */}

            <Route
              element={<ProtectedRoute role="doctor" />}
            >
              <Route
                path="/doctor"
                element={<DoctorDashboardLayout />}
              >
                <Route
                  index
                  element={
                    <Navigate to="dashboard" replace />
                  }
                />

                <Route
                  path="dashboard"
                  element={<DoctorDashboard />}
                />

                <Route
                  path="profile"
                  element={<DoctorProfile />}
                />

                <Route
                  path="active-patients"
                  element={<ActivePatients />}
                />

                <Route
                  path="register-patient"
                  element={<RegisterPatient />}
                />

                <Route
                  path="verify-patient"
                  element={<VerifyPatient />}
                />


                {/* Read-only patient medical history */}

                <Route
                  path="workspace/:grantId/*"
                  element={<PatientWorkspace />}
                />


                {/* Doctor consultation list */}

                <Route
                  path="consultations/:grantId"
                  element={<Consultations />}
                />


                {/* Doctor clinical consultation workspace */}

                <Route
                  path="consultations/:grantId/:visitCode/*"
                  element={<ConsultationWorkspace />}
                />


                {/* Doctor fallback */}

                <Route
                  path="*"
                  element={
                    <Navigate
                      to="/doctor/dashboard"
                      replace
                    />
                  }
                />
              </Route>
            </Route>


            {/* ======================================
                APPLICATION FALLBACK
            ====================================== */}

            <Route
              path="*"
              element={<Navigate to="/" replace />}
            />

          </Routes>
        </Suspense>
      </AuthProvider>
    </BrowserRouter>
  )
}