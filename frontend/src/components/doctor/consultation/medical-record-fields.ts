export const MEDICAL_RECORD_FIELDS = [
  { key: "symptoms", label: "Symptoms", maxLength: 10000 },
  { key: "symptom_duration", label: "Symptom duration", maxLength: 150 },
  { key: "medical_history", label: "Medical history", maxLength: 10000 },
  { key: "allergy_summary", label: "Allergy summary", maxLength: 10000 },
  { key: "current_medications", label: "Current medications", maxLength: 10000 },
  { key: "physical_examination", label: "Physical examination", maxLength: 10000 },
  { key: "provisional_diagnosis", label: "Provisional diagnosis", maxLength: 10000 },
  { key: "final_diagnosis", label: "Final diagnosis", maxLength: 10000 },
  { key: "diagnosis_code", label: "Diagnosis code", maxLength: 30 },
  { key: "treatment_plan", label: "Treatment plan", maxLength: 10000 },
  { key: "clinical_notes", label: "Clinical notes", maxLength: 10000 },
  { key: "patient_instructions", label: "Patient instructions", maxLength: 10000 },
] as const