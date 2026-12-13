
import api from "@/api/client"

import type {
  PatientProfile,
  PatientDashboardData,
  RecentVisit,
  HospitalVisit,
  MedicalRecord,
  Prescription,
  PrescriptionDetail,
  LabReport,
  Appointment,
  Referral,
  FollowUp,
  VitalSign,
  HealthTrends,
  PatientAllergy,
  PatientAccessHistory,
} from "@/types/patient"

const BASE = "/api/patient"

interface Pagination {
  offset?: number
  limit?: number
}

async function get<T>(
  path: string,
  params?: object,
  signal?: AbortSignal,
): Promise<T> {
  const response = await api.get<T>(
    `${BASE}${path}`,
    { params, signal },
  )

  return response.data
}

export const patientApi = {
  getProfile: (signal?: AbortSignal) =>
    get<PatientProfile>(
      "/profile", undefined, signal,
    ),

  getDashboard: (signal?: AbortSignal) =>
    get<PatientDashboardData>(
      "/dashboard", undefined, signal,
    ),

  getRecentVisits: (signal?: AbortSignal) =>
    get<RecentVisit[]>(
      "/visits/recent", undefined, signal,
    ),

  getVisits: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<HospitalVisit[]>(
      "/visits", params, signal,
    ),

  getVisit: (
    code: string,
    signal?: AbortSignal,
  ) =>
    get<HospitalVisit>(
      `/visits/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getMedicalRecords: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<MedicalRecord[]>(
      "/medical-records", params, signal,
    ),

  getMedicalRecord: (
    code: string,
    signal?: AbortSignal,
  ) =>
    get<MedicalRecord>(
      `/medical-records/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getPrescriptions: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<Prescription[]>(
      "/prescriptions", params, signal,
    ),

  getPrescription: (
    code: string,
    signal?: AbortSignal,
  ) =>
    get<PrescriptionDetail>(
      `/prescriptions/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getLabReports: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<LabReport[]>(
      "/lab-reports", params, signal,
    ),

  getLabReport: (
    code: string,
    signal?: AbortSignal,
  ) =>
    get<LabReport>(
      `/lab-reports/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getAppointments: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<Appointment[]>(
      "/appointments", params, signal,
    ),

  getReferrals: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<Referral[]>(
      "/referrals", params, signal,
    ),

  getFollowUps: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<FollowUp[]>(
      "/follow-ups", params, signal,
    ),

  getVitalSigns: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<VitalSign[]>(
      "/vital-signs", params, signal,
    ),

  getHealthTrends: (
    limit = 100,
    signal?: AbortSignal,
  ) =>
    get<HealthTrends>(
      "/health-trends", { limit }, signal,
    ),

  getAllergies: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<PatientAllergy[]>(
      "/allergies", params, signal,
    ),

  getAccessHistory: (
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<PatientAccessHistory[]>(
      "/access-history", params, signal,
    ),
}
