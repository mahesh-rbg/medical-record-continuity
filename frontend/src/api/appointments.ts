import api from "@/api/client"

import type {
  ClinicalAppointment,
  CreateAppointmentRequest,
  AppointmentTransitionRequest,
} from "@/types/appointment"

function base(grantId: number) {
  return `/api/doctor/clinical/${grantId}/appointments`
}

export const appointmentApi = {
  async getAppointments(
    grantId: number,
    params: { offset?: number; limit?: number } = {},
    signal?: AbortSignal,
  ) {
    const response = await api.get<ClinicalAppointment[]>(
      base(grantId),
      { params, signal },
    )

    return response.data
  },

  async createAppointment(
    grantId: number,
    payload: CreateAppointmentRequest,
    signal?: AbortSignal,
  ) {
    const response = await api.post<ClinicalAppointment>(
      base(grantId),
      payload,
      { signal },
    )

    return response.data
  },

  async transitionAppointment(
    grantId: number,
    appointmentCode: string,
    payload: AppointmentTransitionRequest,
    signal?: AbortSignal,
  ) {
    const response = await api.post<ClinicalAppointment>(
      `${base(grantId)}/${encodeURIComponent(appointmentCode)}/transition`,
      payload,
      { signal },
    )

    return response.data
  },
}
