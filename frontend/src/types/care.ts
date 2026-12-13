
import type {
  Referral,
  FollowUp,
} from "@/types/patient"

export type CareAction =
  | "accept"
  | "decline"
  | "cancel"
  | "complete"

export interface CareTarget {
  doctor_id: number
  doctor_code: string
  doctor_name: string
  specialization: string
  hospital_id: number
  hospital_name: string
}

export interface ClinicalReferral extends Referral {
  allowed_actions: CareAction[]
}

export interface ClinicalFollowUp extends FollowUp {
  allowed_actions: CareAction[]
}

export interface CreateReferralRequest {
  source_visit_code: string
  target_doctor_id: number
  target_hospital_id: number
  referral_reason: string
  clinical_summary: string | null
  priority: "routine" | "urgent" | "emergency"
  recommended_by: string | null
}

export type FollowUpType =
  | "treatment_review"
  | "lab_result_review"
  | "medication_review"
  | "post_procedure"
  | "chronic_care"
  | "general"

export interface CreateFollowUpRequest {
  source_visit_code: string
  target_doctor_id: number
  target_hospital_id: number
  follow_up_type: FollowUpType
  reason: string
  instructions: string | null
  priority: "routine" | "urgent"
  due_at: string
}

export interface CareTransitionRequest {
  action: CareAction
  reason: string | null
  completed_visit_code: string | null
}
