
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import { AuthProvider } from "@/context/AuthProvider";
import { ProtectedRoute } from "@/routes/ProtectedRoute";

import { HomePage } from "@/pages/HomePage";
import { PatientLogin } from "@/pages/auth/PatientLogin";
import { DoctorLogin } from "@/pages/auth/DoctorLogin";

import { PatientDashboard } from "@/pages/patient/PatientDashboard";
import { DoctorDashboard } from "@/pages/doctor/DoctorDashboard";

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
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

          <Route
            element={
              <ProtectedRoute role="patient" />
            }
          >
            <Route
              path="/patient/dashboard"
              element={<PatientDashboard />}
            />
          </Route>

          <Route
            element={
              <ProtectedRoute role="doctor" />
            }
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
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
