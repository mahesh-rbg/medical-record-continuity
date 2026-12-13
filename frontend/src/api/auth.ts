
import api from "./client";

import type {
  AuthenticationResponse,
  DoctorIdentity,
  DoctorOTPRequest,
  HospitalAffiliation,
  MessageResponse,
  OTPChallenge,
  OTPVerificationRequest,
  PatientAccessDOBRequest,
  PatientAccessGrant,
  PatientAccessOTPRequest,
  PatientAccessOTPVerifyRequest,
  PatientDOBLoginRequest,
  PatientIdentity,
  PatientOTPRequest,
  SessionExpiry,
  SessionStatus,
} from "@/types/auth";

const AUTH = "/api/auth";

const ACCESS =
  `${AUTH}/doctor/patient-access`;

export const authApi = {
  async patientDOBLogin(
    payload: PatientDOBLoginRequest,
  ) {
    const { data } =
      await api.post<AuthenticationResponse>(
        `${AUTH}/patient/login/dob`,
        payload,
      );

    return data;
  },

  async requestPatientOTP(
    payload: PatientOTPRequest,
  ) {
    const { data } =
      await api.post<OTPChallenge>(
        `${AUTH}/patient/otp/request`,
        payload,
      );

    return data;
  },

  async verifyPatientOTP(
    payload: OTPVerificationRequest,
  ) {
    const { data } =
      await api.post<AuthenticationResponse>(
        `${AUTH}/patient/otp/verify`,
        payload,
      );

    return data;
  },

  async requestDoctorOTP(
    payload: DoctorOTPRequest,
  ) {
    const { data } =
      await api.post<OTPChallenge>(
        `${AUTH}/doctor/otp/request`,
        payload,
      );

    return data;
  },

  async verifyDoctorOTP(
    payload: OTPVerificationRequest,
  ) {
    const { data } =
      await api.post<AuthenticationResponse>(
        `${AUTH}/doctor/otp/verify`,
        payload,
      );

    return data;
  },

  async getSession() {
    const { data } =
      await api.get<SessionStatus>(
        `${AUTH}/session`,
      );

    return data;
  },

  async getPatientProfile() {
    const { data } =
      await api.get<PatientIdentity>(
        `${AUTH}/patient/me`,
      );

    return data;
  },

  async getDoctorProfile() {
    const { data } =
      await api.get<DoctorIdentity>(
        `${AUTH}/doctor/me`,
      );

    return data;
  },

  async getDoctorHospitals() {
    const { data } =
      await api.get<HospitalAffiliation[]>(
        `${AUTH}/doctor/hospitals`,
      );

    return data;
  },

  async getHospital(hospitalId: number) {
    const { data } =
      await api.get<HospitalAffiliation>(
        `${AUTH}/doctor/hospitals/${hospitalId}`,
      );

    return data;
  },

  async getSessionExpiry() {
    const { data } =
      await api.get<SessionExpiry>(
        `${AUTH}/session/expiry`,
      );

    return data;
  },

  async logout() {
    const { data } =
      await api.post<MessageResponse>(
        `${AUTH}/logout`,
      );

    return data;
  },

  async checkCSRF() {
    const { data } =
      await api.post<MessageResponse>(
        `${AUTH}/csrf/check`,
      );

    return data;
  },
};

export const patientAccessApi = {
  async verifyDOB(
    payload: PatientAccessDOBRequest,
  ) {
    const { data } =
      await api.post<PatientAccessGrant>(
        `${ACCESS}/dob`,
        payload,
      );

    return data;
  },

  async requestOTP(
    payload: PatientAccessOTPRequest,
  ) {
    const { data } =
      await api.post<OTPChallenge>(
        `${ACCESS}/otp/request`,
        payload,
      );

    return data;
  },

  async verifyOTP(
    payload: PatientAccessOTPVerifyRequest,
  ) {
    const { data } =
      await api.post<PatientAccessGrant>(
        `${ACCESS}/otp/verify`,
        payload,
      );

    return data;
  },

  async getGrants() {
    const { data } =
      await api.get<PatientAccessGrant[]>(
        `${ACCESS}/grants`,
      );

    return data;
  },

  async getGrant(grantId: number) {
    const { data } =
      await api.get<PatientAccessGrant>(
        `${ACCESS}/grants/${grantId}`,
      );

    return data;
  },

  async revokeGrant(grantId: number) {
    const { data } =
      await api.post<MessageResponse>(
        `${ACCESS}/grants/${grantId}/revoke`,
      );

    return data;
  },

  async revokeAllGrants() {
    const { data } =
      await api.post<MessageResponse>(
        `${ACCESS}/grants/revoke-all`,
      );

    return data;
  },
};
