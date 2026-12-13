
import type {
  VerificationMethod,
} from "@/types/auth"

import type {
  PatientProfile,
  DashboardCounts,
  RecentVisit,
} from "@/types/patient"


// ==================================================
// DOCTOR PROFILE
// ==================================================

export interface DoctorProfile {
  doctor_code: string
  full_name: string
  registration_number: string
  specialization: string
  qualification: string | null
  phone_number: string
  email: string | null
  is_verified: boolean
  is_active: boolean
  created_at: string
  updated_at: string
}


// ==================================================
// AUTHORIZED HOSPITAL
// ==================================================

export interface DoctorHospital {
  hospital_id: number
  hospital_code: string
  hospital_name: string
  hospital_type: string | null
  department: string | null
  designation: string | null
  address: string
  city: string
  state: string
  postal_code: string | null
  phone_number: string | null
  email: string | null
}


// ==================================================
// DOCTOR DASHBOARD
// ==================================================

export interface DoctorDashboardCounts {
  todays_visits: number
  total_visits: number
  in_progress_visits: number
  completed_visits: number
  upcoming_appointments: number
  active_referrals: number
  pending_follow_ups: number
  overdue_follow_ups: number
  active_patient_access_grants: number
}

export interface DoctorDashboardData {
  doctor_code: string
  doctor_name: string
  specialization: string
  hospital: DoctorHospital
  counts: DoctorDashboardCounts
  generated_at: string
}


// ==================================================
// ACTIVE PATIENT ACCESS
// ==================================================

export interface DoctorActivePatient {
  grant_id: number
  patient_code: string
  patient_name: string
  hospital_id: number
  verification_method: VerificationMethod
  access_reason: string
  granted_at: string
  expires_at: string
  remaining_seconds: number
}


// ==================================================
// PATIENT REGISTRATION
// ==================================================

export interface PatientRegistrationRequest {
  dummy_aadhaar: string
  full_name: string
  date_of_birth: string
  gender?: string | null
  blood_group?: string | null
  phone_number?: string | null
  email?: string | null
  address?: string | null
  city?: string | null
  state?: string | null
  postal_code?: string | null
  emergency_contact_name?: string | null
  emergency_contact_phone?: string | null
}

export interface PatientRegistrationResponse {
  patient_code: string
  full_name: string
  masked_aadhaar: string
  hospital_id: number
  registered_at: string
  access_granted: false
  message: string
}


// ==================================================
// VERIFIED PATIENT WORKSPACE
// ==================================================

export interface WorkspaceAccess {
  grant_id: number
  doctor_code: string
  doctor_name: string
  hospital_id: number
  hospital_code: string
  hospital_name: string
  verification_method: VerificationMethod
  access_reason: string
  granted_at: string
  expires_at: string
  remaining_seconds: number
  access_mode: "read_only"
}

export interface PatientWorkspace {
  access: WorkspaceAccess
  patient: PatientProfile
  counts: DashboardCounts
  recent_visits: RecentVisit[]
  hospitals_visited: number
  data_status: "empty" | "available"
  generated_at: string
}


// ==================================================
// MEDICAL TIMELINE
// ==================================================

export type MedicalTimelineEventType =
  | "hospital_visit"
  | "medical_record"
  | "prescription"
  | "lab_report"
  | "appointment"
  | "referral"
  | "follow_up"
  | "vital_sign"
  | "allergy"

export interface MedicalTimelineEvent {
  event_type: MedicalTimelineEventType
  event_code: string | null
  visit_code: string | null
  title: string
  description: string | null
  doctor_name: string | null
  hospital_name: string | null
  status: string | null
  occurred_at: string
}

export interface MedicalTimeline {
  patient_code: string
  events: MedicalTimelineEvent[]
  offset: number
  limit: number
  returned_count: number
  has_more: boolean
  generated_at: string
}


// ==================================================
// PAGINATION
// ==================================================

export interface Pagination {
  offset?: number
  limit?: number
}
