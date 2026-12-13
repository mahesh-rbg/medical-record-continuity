
import api from "@/api/client"

import type {
  DoctorProfile,
  DoctorHospital,
  DoctorDashboardData,
  DoctorActivePatient,
  PatientRegistrationRequest,
  PatientRegistrationResponse,
} from "@/types/doctor"

const BASE = "/api/doctor"


async function get<T>(
  path: string,
  signal?: AbortSignal,
): Promise<T> {
  const response = await api.get<T>(
    `${BASE}${path}`,
    { signal },
  )

  return response.data
}


export const doctorApi = {

  getProfile: (
    signal?: AbortSignal,
  ) =>
    get<DoctorProfile>(
      "/profile",
      signal,
    ),

  getHospitals: (
    signal?: AbortSignal,
  ) =>
    get<DoctorHospital[]>(
      "/hospitals",
      signal,
    ),

  getDashboard: (
    hospitalId: number,
    signal?: AbortSignal,
  ) =>
    get<DoctorDashboardData>(
      `/hospitals/${hospitalId}/dashboard`,
      signal,
    ),

  getActivePatients: (
    hospitalId: number,
    signal?: AbortSignal,
  ) =>
    get<DoctorActivePatient[]>(
      `/hospitals/${hospitalId}/active-patients`,
      signal,
    ),

  async registerPatient(
    hospitalId: number,
    payload: PatientRegistrationRequest,
  ): Promise<PatientRegistrationResponse> {

    const response =
      await api.post<PatientRegistrationResponse>(
        `${BASE}/hospitals/${hospitalId}/patients/register`,
        payload,
      )

    return response.data
  },
}
