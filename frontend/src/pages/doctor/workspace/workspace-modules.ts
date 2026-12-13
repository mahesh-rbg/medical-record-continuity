
import {
  patientWorkspaceApi,
} from "@/api/patient-workspace"

import type { Pagination } from "@/types/doctor"

export interface WorkspaceModule {
  title: string
  description: string

  fetchList: (
    grantId: number,
    params: Pagination,
    signal: AbortSignal,
  ) => Promise<object[]>

  codeField?: string
  titleField?: string

  fetchDetail?: (
    grantId: number,
    code: string,
    signal: AbortSignal,
  ) => Promise<object>
}

export const workspaceModules: Record<
  string,
  WorkspaceModule
> = {
  visits: {
    title: "Hospital visits",
    description:
      "Previous consultations across authorized hospitals.",
    fetchList: patientWorkspaceApi.getVisits,
    fetchDetail: patientWorkspaceApi.getVisit,
    codeField: "visit_code",
    titleField: "hospital_name",
  },

  "medical-records": {
    title: "Medical records",
    description:
      "Finalized and amended clinical reports from previous consultations.",
    fetchList: patientWorkspaceApi.getMedicalRecords,
    fetchDetail: patientWorkspaceApi.getMedicalRecord,
    codeField: "record_code",
    titleField: "final_diagnosis",
  },

  prescriptions: {
    title: "Prescriptions",
    description:
      "Issued prescriptions and recorded medicine instructions.",
    fetchList: patientWorkspaceApi.getPrescriptions,
    fetchDetail: patientWorkspaceApi.getPrescription,
    codeField: "prescription_code",
    titleField: "prescription_code",
  },

  "lab-reports": {
    title: "Laboratory reports",
    description:
      "Completed laboratory investigations and recorded results.",
    fetchList: patientWorkspaceApi.getLabReports,
    fetchDetail: patientWorkspaceApi.getLabReport,
    codeField: "report_code",
    titleField: "test_name",
  },

  appointments: {
    title: "Appointments",
    description:
      "Scheduled consultations and appointment history.",
    fetchList: patientWorkspaceApi.getAppointments,
    codeField: "appointment_code",
    titleField: "appointment_reason",
  },

  referrals: {
    title: "Referrals",
    description:
      "Specialist referrals and cross-hospital referral history.",
    fetchList: patientWorkspaceApi.getReferrals,
    codeField: "referral_code",
    titleField: "target_specialization",
  },

  "follow-ups": {
    title: "Follow-ups",
    description:
      "Treatment reviews, pending recommendations and overdue follow-ups.",
    fetchList: patientWorkspaceApi.getFollowUps,
    codeField: "follow_up_code",
    titleField: "reason",
  },

  "vital-signs": {
    title: "Vital signs",
    description:
      "Recorded clinical measurements across hospital visits.",
    fetchList: patientWorkspaceApi.getVitalSigns,
    titleField: "hospital_name",
  },

  allergies: {
    title: "Allergies",
    description:
      "Documented allergy history. Missing records do not establish absence of allergies.",
    fetchList: patientWorkspaceApi.getAllergies,
    titleField: "allergen",
  },
}
