// Generated from FastAPI OpenAPI.
// Clinical API request and response contracts.
// Regenerate when backend schemas change.

export interface AmendMedicalRecordRequest {
  symptoms?: string | null
  symptom_duration?: string | null
  medical_history?: string | null
  allergy_summary?: string | null
  current_medications?: string | null
  physical_examination?: string | null
  provisional_diagnosis?: string | null
  final_diagnosis?: string | null
  diagnosis_code?: string | null
  treatment_plan?: string | null
  clinical_notes?: string | null
  patient_instructions?: string | null
  expected_version: number
  change_reason: string
}

export interface CancelLabOrderRequest {
  expected_revision: string
  cancellation_reason: string
}

export interface CancelPrescriptionRequest {
  expected_revision: string
  cancellation_reason: string
}

export interface CancelVisitRequest {
  cancellation_reason: string
}

export interface ClinicalLabReportResponse {
  report_code: string
  visit_code: string
  doctor_code: string
  doctor_name: string
  hospital_code: string
  hospital_name: string
  reviewed_by_doctor_name: string | null
  test_name: string
  test_category: string | null
  laboratory_name: string | null
  specimen_type: string | null
  clinical_reason: string | null
  priority: "routine" | "urgent" | "stat"
  status: "ordered" | "sample_collected" | "processing" | "completed" | "cancelled"
  ordered_at: string
  sample_collected_at: string | null
  reported_at: string | null
  result_value: string | null
  result_unit: string | null
  reference_range: string | null
  result_flag: "normal" | "abnormal" | "critical" | "not_applicable" | null
  findings: string | null
  interpretation: string | null
  notes: string | null
  cancelled_at: string | null
  cancellation_reason: string | null
  created_at: string
  updated_at: string
  revision: string
}

export interface ClinicalMedicalRecordResponse {
  symptoms?: string | null
  symptom_duration?: string | null
  medical_history?: string | null
  allergy_summary?: string | null
  current_medications?: string | null
  physical_examination?: string | null
  provisional_diagnosis?: string | null
  final_diagnosis?: string | null
  diagnosis_code?: string | null
  treatment_plan?: string | null
  clinical_notes?: string | null
  patient_instructions?: string | null
  record_code: string
  visit_code: string
  doctor_code: string
  doctor_name: string
  hospital_code: string
  hospital_name: string
  status: "draft" | "finalized" | "amended"
  version_number: number
  finalized_at: string | null
  is_archived: boolean
  archived_at: string | null
  created_at: string
  updated_at: string
}

export interface ClinicalPrescriptionItemResponse {
  medicine_name: string
  generic_name?: string | null
  strength?: string | null
  dosage_form?: string | null
  dose: string
  frequency: string
  route: string
  duration_days?: number | null
  quantity?: number | null
  quantity_unit?: string | null
  start_date?: string | null
  end_date?: string | null
  instructions?: string | null
  line_number: number
}

export interface ClinicalPrescriptionResponse {
  prescription_code: string
  visit_code: string
  doctor_code: string
  doctor_name: string
  hospital_code: string
  hospital_name: string
  prescription_date: string
  general_instructions: string | null
  status: "draft" | "issued" | "cancelled"
  issued_at: string | null
  cancelled_at: string | null
  cancellation_reason: string | null
  created_at: string
  updated_at: string
  revision: string
  items: Array<ClinicalPrescriptionItemResponse>
}

export interface ClinicalVisitResponse {
  visit_code: string
  patient_code: string
  patient_name: string
  doctor_code: string
  doctor_name: string
  hospital_id: number
  hospital_name: string
  visit_date: string
  visit_type: "outpatient" | "inpatient" | "emergency" | "follow_up"
  chief_complaint: string
  status: "in_progress" | "completed" | "cancelled"
  completed_at: string | null
  cancellation_reason: string | null
  created_at: string
  updated_at: string
}

export interface ClinicalVitalSignResponse {
  vital_id: number
  visit_code: string
  measured_by_doctor_code: string
  measured_by_doctor_name: string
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
  notes: string | null
  created_at: string
}

export interface CompleteLabReportRequest {
  expected_revision: string
  result_value?: string | null
  result_unit?: string | null
  reference_range?: string | null
  result_flag?: "normal" | "abnormal" | "critical" | "not_applicable" | null
  findings?: string | null
  interpretation?: string | null
  notes?: string | null
}

export interface CreateLabOrderRequest {
  test_name: string
  test_category?: string | null
  laboratory_name?: string | null
  specimen_type?: string | null
  clinical_reason?: string | null
  priority?: "routine" | "urgent" | "stat"
}

export interface CreateMedicalRecordRequest {
  symptoms?: string | null
  symptom_duration?: string | null
  medical_history?: string | null
  allergy_summary?: string | null
  current_medications?: string | null
  physical_examination?: string | null
  provisional_diagnosis?: string | null
  final_diagnosis?: string | null
  diagnosis_code?: string | null
  treatment_plan?: string | null
  clinical_notes?: string | null
  patient_instructions?: string | null
}

export interface CreatePrescriptionRequest {
  general_instructions?: string | null
  items: Array<PrescriptionItemRequest>
}

export interface CreateVisitRequest {
  visit_type?: "outpatient" | "inpatient" | "emergency" | "follow_up"
  chief_complaint: string
}

export interface CreateVitalSignRequest {
  height_cm?: number | string | null
  weight_kg?: number | string | null
  temperature_c?: number | string | null
  systolic_bp?: number | null
  diastolic_bp?: number | null
  pulse_rate?: number | null
  spo2_percent?: number | string | null
  respiratory_rate?: number | null
  blood_glucose_mg_dl?: number | string | null
  pain_score?: number | null
  notes?: string | null
}

export interface FinalizeMedicalRecordRequest {
  expected_version: number
  change_reason: string
}

export interface IssuePrescriptionRequest {
  expected_revision: string
}

export interface LabTransitionRequest {
  expected_revision: string
}

export interface PrescriptionItemRequest {
  medicine_name: string
  generic_name?: string | null
  strength?: string | null
  dosage_form?: string | null
  dose: string
  frequency: string
  route: string
  duration_days?: number | null
  quantity?: number | null
  quantity_unit?: string | null
  start_date?: string | null
  end_date?: string | null
  instructions?: string | null
}

export interface RecordVersionResponse {
  record_code: string
  version_number: number
  changed_by_doctor_code: string
  changed_by_doctor_name: string
  change_type: "created" | "updated" | "finalized" | "amended" | "archived" | "restored"
  change_reason: string
  snapshot_data: Record<string, unknown>
  snapshot_checksum: string
  checksum_valid: boolean
  created_at: string
}

export interface UpdateLabOrderRequest {
  test_name: string
  test_category?: string | null
  laboratory_name?: string | null
  specimen_type?: string | null
  clinical_reason?: string | null
  priority?: "routine" | "urgent" | "stat"
  expected_revision: string
}

export interface UpdateMedicalRecordRequest {
  symptoms?: string | null
  symptom_duration?: string | null
  medical_history?: string | null
  allergy_summary?: string | null
  current_medications?: string | null
  physical_examination?: string | null
  provisional_diagnosis?: string | null
  final_diagnosis?: string | null
  diagnosis_code?: string | null
  treatment_plan?: string | null
  clinical_notes?: string | null
  patient_instructions?: string | null
  expected_version: number
  change_reason: string
}

export interface UpdatePrescriptionRequest {
  general_instructions?: string | null
  items: Array<PrescriptionItemRequest>
  expected_revision: string
}

export interface UpdateVisitRequest {
  visit_type: "outpatient" | "inpatient" | "emergency" | "follow_up"
  chief_complaint: string
}
