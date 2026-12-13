
import api from "@/api/client"

import type {
  PatientWorkspace,
  MedicalTimeline,
  Pagination,
} from "@/types/doctor"

import type {
  PatientProfile,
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
} from "@/types/patient"


const BASE = "/api/doctor/patient-workspace"


async function get<T>(
  grantId: number,
  path: string,
  params?: object,
  signal?: AbortSignal,
): Promise<T> {

  if (
    !Number.isSafeInteger(grantId) ||
    grantId <= 0
  ) {
    throw new Error(
      "Invalid patient access grant.",
    )
  }

  const response = await api.get<T>(
    `${BASE}/${grantId}${path}`,
    {
      params,
      signal,
    },
  )

  return response.data
}


export const patientWorkspaceApi = {

  getOverview: (
    grantId: number,
    signal?: AbortSignal,
  ) =>
    get<PatientWorkspace>(
      grantId,
      "/overview",
      undefined,
      signal,
    ),

  getProfile: (
    grantId: number,
    signal?: AbortSignal,
  ) =>
    get<PatientProfile>(
      grantId,
      "/profile",
      undefined,
      signal,
    ),

  getVisits: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<HospitalVisit[]>(
      grantId,
      "/visits",
      params,
      signal,
    ),

  getVisit: (
    grantId: number,
    code: string,
    signal?: AbortSignal,
  ) =>
    get<HospitalVisit>(
      grantId,
      `/visits/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getMedicalRecords: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<MedicalRecord[]>(
      grantId,
      "/medical-records",
      params,
      signal,
    ),

  getMedicalRecord: (
    grantId: number,
    code: string,
    signal?: AbortSignal,
  ) =>
    get<MedicalRecord>(
      grantId,
      `/medical-records/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getPrescriptions: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<Prescription[]>(
      grantId,
      "/prescriptions",
      params,
      signal,
    ),

  getPrescription: (
    grantId: number,
    code: string,
    signal?: AbortSignal,
  ) =>
    get<PrescriptionDetail>(
      grantId,
      `/prescriptions/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getLabReports: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<LabReport[]>(
      grantId,
      "/lab-reports",
      params,
      signal,
    ),

  getLabReport: (
    grantId: number,
    code: string,
    signal?: AbortSignal,
  ) =>
    get<LabReport>(
      grantId,
      `/lab-reports/${encodeURIComponent(code)}`,
      undefined,
      signal,
    ),

  getAppointments: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<Appointment[]>(
      grantId,
      "/appointments",
      params,
      signal,
    ),

  getReferrals: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<Referral[]>(
      grantId,
      "/referrals",
      params,
      signal,
    ),

  getFollowUps: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<FollowUp[]>(
      grantId,
      "/follow-ups",
      params,
      signal,
    ),

  getVitalSigns: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<VitalSign[]>(
      grantId,
      "/vital-signs",
      params,
      signal,
    ),

  getHealthTrends: (
    grantId: number,
    limit = 100,
    signal?: AbortSignal,
  ) =>
    get<HealthTrends>(
      grantId,
      "/health-trends",
      { limit },
      signal,
    ),

  getAllergies: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<PatientAllergy[]>(
      grantId,
      "/allergies",
      params,
      signal,
    ),

  getTimeline: (
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<MedicalTimeline>(
      grantId,
      "/timeline",
      params,
      signal,
    ),
}
