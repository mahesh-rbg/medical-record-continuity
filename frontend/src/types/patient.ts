
export interface PatientProfile {
  patient_code: string
  full_name: string
  date_of_birth: string
  age: number
  gender: string | null
  blood_group: string | null
  phone_number: string | null
  email: string | null
  address: string | null
  city: string | null
  state: string | null
  postal_code: string | null
  emergency_contact_name: string | null
  emergency_contact_phone: string | null
  masked_aadhaar: string
  created_at: string
  updated_at: string
}

export interface DashboardCounts {
  hospital_visits: number
  medical_records: number
  prescriptions: number
  lab_reports: number
  upcoming_appointments: number
  active_referrals: number
  pending_follow_ups: number
  overdue_follow_ups: number
}

export interface RecentVisit {
  visit_code: string
  visit_date: string
  visit_type: string
  chief_complaint: string
  status: string
  doctor_name: string
  hospital_name: string
}

export interface PatientDashboardData {
  patient_code: string
  full_name: string
  counts: DashboardCounts
  recent_visits: RecentVisit[]
  data_status: "empty" | "available"
  generated_at: string
}

export interface HospitalVisit extends RecentVisit {
  completed_at: string | null
}

export interface MedicalRecord {
  record_code: string
  visit_code: string
  visit_date: string
  doctor_name: string
  hospital_name: string
  symptoms: string | null
  symptom_duration: string | null
  medical_history: string | null
  allergy_summary: string | null
  current_medications: string | null
  physical_examination: string | null
  provisional_diagnosis: string | null
  final_diagnosis: string | null
  diagnosis_code: string | null
  treatment_plan: string | null
  clinical_notes: string | null
  patient_instructions: string | null
  status: string
  version_number: number
  finalized_at: string | null
}

export interface Prescription {
  prescription_code: string
  visit_code: string
  prescription_date: string
  doctor_name: string
  hospital_name: string
  general_instructions: string | null
  status: string
  issued_at: string | null
}

export interface PrescriptionItem {
  line_number: number
  medicine_name: string
  generic_name: string | null
  strength: string | null
  dosage_form: string | null
  dose: string
  frequency: string
  route: string
  duration_days: number | null
  quantity: number | null
  quantity_unit: string | null
  start_date: string | null
  end_date: string | null
  instructions: string | null
}

export interface PrescriptionDetail extends Prescription {
  items: PrescriptionItem[]
}

export interface LabReport {
  report_code: string
  visit_code: string
  doctor_name: string
  hospital_name: string
  test_name: string
  test_category: string | null
  laboratory_name: string | null
  specimen_type: string | null
  clinical_reason: string | null
  priority: string
  status: string
  ordered_at: string
  sample_collected_at: string | null
  reported_at: string | null
  result_value: string | null
  result_unit: string | null
  reference_range: string | null
  result_flag: string | null
  findings: string | null
  interpretation: string | null
  notes: string | null
}

export interface Appointment {
  appointment_code: string
  appointment_type: string
  appointment_reason: string
  doctor_name: string
  hospital_name: string
  scheduled_start_at: string
  scheduled_end_at: string
  status: string
  confirmed_at: string | null
  checked_in_at: string | null
  completed_at: string | null
  cancelled_at: string | null
  cancellation_reason: string | null
  notes: string | null
}

export interface Referral {
  referral_code: string
  source_visit_code: string
  referred_by_doctor_name: string
  source_hospital_name: string
  target_doctor_name: string | null
  target_hospital_name: string | null
  target_specialization: string
  referral_reason: string
  clinical_summary: string | null
  priority: string
  status: string
  referred_at: string
  recommended_by: string | null
  accepted_at: string | null
  completed_at: string | null
  outcome_summary: string | null
  closure_reason: string | null
}

export interface FollowUp {
  follow_up_code: string
  source_visit_code: string
  recommended_by_doctor_name: string
  source_hospital_name: string
  target_doctor_name: string | null
  target_hospital_name: string | null
  follow_up_type: string
  reason: string
  instructions: string | null
  priority: string
  status: string
  recommended_at: string
  due_at: string
  is_overdue: boolean
  display_status: string
  completed_at: string | null
  outcome_summary: string | null
  cancelled_at: string | null
  cancellation_reason: string | null
}

export interface HealthTrendPoint {
  measured_at: string
  height_cm: number | null
  weight_kg: number | null
  temperature_c: number | null
  systolic_bp: number | null
  diastolic_bp: number | null
  pulse_rate: number | null
  spo2_percent: number | null
  respiratory_rate: number | null
  blood_glucose_mg_dl: number | null
  pain_score: number | null
  bmi: number | null
}

export interface VitalSign extends HealthTrendPoint {
  visit_code: string
  doctor_name: string
  hospital_name: string
  notes: string | null
}

export interface HealthTrends {
  measurement_count: number
  points: HealthTrendPoint[]
}

export interface PatientAllergy {
  allergen: string
  allergy_type: string
  reaction: string | null
  severity: string
  onset_date: string | null
  status: string
  notes: string | null
  recorded_by_doctor_name: string
  recorded_at: string
}

export interface PatientAccessHistory {
  doctor_name: string
  hospital_name: string | null
  action: string
  outcome: string
  verification_method: string | null
  occurred_at: string
}
