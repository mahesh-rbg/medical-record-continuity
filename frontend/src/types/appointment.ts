import type { Appointment } from "@/types/patient"

export type AppointmentType =
  | "consultation"
  | "referral"
  | "follow_up"

export type AppointmentAction =
  | "confirm"
  | "check_in"
  | "complete"
  | "cancel"
  | "no_show"

export interface ClinicalAppointment extends Appointment {
  referral_code: string | null
  follow_up_code: string | null
  completed_visit_code: string | null
  allowed_actions: AppointmentAction[]
}

export interface CreateAppointmentRequest {
  appointment_type: AppointmentType
  care_code: string | null
  appointment_reason: string
  scheduled_start_at: string
  scheduled_end_at: string
  notes: string | null
}

export interface AppointmentTransitionRequest {
  action: AppointmentAction
  reason?: string
  completed_visit_code?: string
}
