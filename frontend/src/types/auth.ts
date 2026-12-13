
export type UserRole = "patient" | "doctor";

export type VerificationMethod = "dob" | "otp";

export interface PatientIdentity {
  patient_code: string;
  full_name: string;
}

export interface DoctorIdentity {
  doctor_code: string;
  full_name: string;
  specialization: string;
  is_verified: boolean;
}

export interface HospitalAffiliation {
  hospital_id: number;
  hospital_code: string;
  hospital_name: string;
  department: string | null;
  designation: string | null;
}

export interface AuthenticationResponse {
  authenticated: true;
  role: UserRole;
  expires_at: string;
  patient: PatientIdentity | null;
  doctor: DoctorIdentity | null;
  hospitals: HospitalAffiliation[];
  message: string;
}

export interface SessionStatus {
  authenticated: boolean;
  role: UserRole | null;
  expires_at: string | null;
  patient: PatientIdentity | null;
  doctor: DoctorIdentity | null;
}

export interface OTPChallenge {
  challenge_id: string;
  expires_at: string;
  expires_in_seconds: number;
  resend_after_seconds: number;
  message: string;
}

export interface OTPVerificationRequest {
  challenge_id: string;
  otp: string;
}

export interface PatientDOBLoginRequest {
  dummy_aadhaar: string;
  date_of_birth: string;
}

export interface PatientOTPRequest {
  dummy_aadhaar: string;
}

export interface DoctorOTPRequest {
  doctor_code: string;
}

export interface PatientAccessContext {
  hospital_id: number;
  access_reason: string;
}

export interface PatientAccessDOBRequest
  extends PatientDOBLoginRequest,
    PatientAccessContext {}

export interface PatientAccessOTPRequest
  extends PatientOTPRequest,
    PatientAccessContext {}

export interface PatientAccessOTPVerifyRequest
  extends OTPVerificationRequest,
    PatientAccessContext {}

export interface PatientAccessGrant {
  grant_id: number;
  patient: PatientIdentity;
  hospital_id: number;
  verification_method: VerificationMethod;
  access_reason: string;
  expires_at: string;
  message: string;
}

export interface SessionExpiry {
  authenticated: boolean;
  role: UserRole;
  expires_at: string;
  remaining_seconds: number;
}

export interface MessageResponse {
  message: string;
}
