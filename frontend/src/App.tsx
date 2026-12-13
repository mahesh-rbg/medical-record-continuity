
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

const DoctorDashboard = lazy(
  () =>
    import("@/pages/doctor/DoctorDashboard").then(
      (module) => ({
        default: module.DoctorDashboard,
      }),
    ),
)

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
            <Route path="/" element={<HomePage />} />

            <Route
              path="/patient/login"
              element={<PatientLogin />}
            />

            <Route
              path="/doctor/login"
              element={<DoctorLogin />}
            />

            <Route
              element={<ProtectedRoute role="patient" />}
            >
              <Route
                path="/patient"
                element={<PatientDashboardLayout />}
              >
                <Route
                  index
                  element={<Navigate to="dashboard" replace />}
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

                <Route
                  path="*"
                  element={
                    <Navigate to="/patient/dashboard" replace />
                  }
                />
              </Route>
            </Route>

            <Route
              element={<ProtectedRoute role="doctor" />}
            >
              <Route
                path="/doctor/dashboard"
                element={<DoctorDashboard />}
              />
            </Route>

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
