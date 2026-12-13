
import api from "@/api/client"

import type {
  CareTarget,
  ClinicalReferral,
  ClinicalFollowUp,
  CreateReferralRequest,
  CreateFollowUpRequest,
  CareTransitionRequest,
} from "@/types/care"

function base(grantId: number) {
  return `/api/doctor/clinical/${grantId}`
}

interface Pagination {
  offset?: number
  limit?: number
}

export const careApi = {
  async getTargets(
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) {
    const response = await api.get<CareTarget[]>(
      `${base(grantId)}/care-targets`,
      { params, signal },
    )
    return response.data
  },

  async getReferrals(
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) {
    const response = await api.get<ClinicalReferral[]>(
      `${base(grantId)}/referrals`,
      { params, signal },
    )
    return response.data
  },

  async createReferral(
    grantId: number,
    payload: CreateReferralRequest,
    signal?: AbortSignal,
  ) {
    const response = await api.post<ClinicalReferral>(
      `${base(grantId)}/referrals`,
      payload,
      { signal },
    )
    return response.data
  },

  async transitionReferral(
    grantId: number,
    code: string,
    payload: CareTransitionRequest,
    signal?: AbortSignal,
  ) {
    const response = await api.post<ClinicalReferral>(
      `${base(grantId)}/referrals/${encodeURIComponent(code)}/transition`,
      payload,
      { signal },
    )
    return response.data
  },

  async getFollowUps(
    grantId: number,
    params: Pagination = {},
    signal?: AbortSignal,
  ) {
    const response = await api.get<ClinicalFollowUp[]>(
      `${base(grantId)}/follow-ups`,
      { params, signal },
    )
    return response.data
  },

  async createFollowUp(
    grantId: number,
    payload: CreateFollowUpRequest,
    signal?: AbortSignal,
  ) {
    const response = await api.post<ClinicalFollowUp>(
      `${base(grantId)}/follow-ups`,
      payload,
      { signal },
    )
    return response.data
  },

  async transitionFollowUp(
    grantId: number,
    code: string,
    payload: CareTransitionRequest,
    signal?: AbortSignal,
  ) {
    const response = await api.post<ClinicalFollowUp>(
      `${base(grantId)}/follow-ups/${encodeURIComponent(code)}/transition`,
      payload,
      { signal },
    )
    return response.data
  },
}
