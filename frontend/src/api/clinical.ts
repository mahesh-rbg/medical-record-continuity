import api from "@/api/client"

import type {
  CreateVisitRequest,
  UpdateVisitRequest,
  CancelVisitRequest,
  ClinicalVisitResponse,

  CreateVitalSignRequest,
  ClinicalVitalSignResponse,

  CreateMedicalRecordRequest,
  UpdateMedicalRecordRequest,
  ClinicalMedicalRecordResponse,

  CreatePrescriptionRequest,
  UpdatePrescriptionRequest,
  IssuePrescriptionRequest,
  CancelPrescriptionRequest,
  ClinicalPrescriptionResponse,

  CreateLabOrderRequest,
  UpdateLabOrderRequest,
  LabTransitionRequest,
  CompleteLabReportRequest,
  CancelLabOrderRequest,
  ClinicalLabReportResponse,

  FinalizeMedicalRecordRequest,
  AmendMedicalRecordRequest,
  RecordVersionResponse,
} from "@/types/clinical"


const BASE = "/api/doctor/clinical"


interface Pagination {
  offset?: number
  limit?: number
}


interface VisitFilters extends Pagination {
  status?: "in_progress" | "completed" | "cancelled"
}


function validateId(id: number): number {

  if (!Number.isSafeInteger(id) || id <= 0) {
    throw new Error("Invalid clinical identifier.")
  }

  return id
}


function encodeCode(code: string): string {

  if (!code.trim() || code.length > 30) {
    throw new Error("Invalid clinical resource code.")
  }

  return encodeURIComponent(code)
}


function visitsPath(grantId: number): string {

  return `${BASE}/${validateId(grantId)}/visits`
}


function visitPath(
  grantId: number,
  visitCode: string,
): string {

  return `${visitsPath(grantId)}/${encodeCode(visitCode)}`
}


function prescriptionPath(
  grantId: number,
  visitCode: string,
  prescriptionCode: string,
): string {

  return (
    `${visitPath(grantId, visitCode)}` +
    `/prescriptions/${encodeCode(prescriptionCode)}`
  )
}


function labPath(
  grantId: number,
  visitCode: string,
  reportCode: string,
): string {

  return (
    `${visitPath(grantId, visitCode)}` +
    `/lab-reports/${encodeCode(reportCode)}`
  )
}


async function get<T>(
  path: string,
  params?: object,
  signal?: AbortSignal,
): Promise<T> {

  const response = await api.get<T>(
    path,
    { params, signal },
  )

  return response.data
}


async function post<T>(
  path: string,
  payload?: object,
  signal?: AbortSignal,
): Promise<T> {

  const response = await api.post<T>(
    path,
    payload,
    { signal },
  )

  return response.data
}


async function patch<T>(
  path: string,
  payload: object,
  signal?: AbortSignal,
): Promise<T> {

  const response = await api.patch<T>(
    path,
    payload,
    { signal },
  )

  return response.data
}


export const clinicalApi = {

  // ========================================
  // VISITS
  // ========================================

  createVisit: (
    grantId: number,
    payload: CreateVisitRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalVisitResponse>(
      visitsPath(grantId),
      payload,
      signal,
    ),

  getVisits: (
    grantId: number,
    params: VisitFilters = {},
    signal?: AbortSignal,
  ) =>
    get<ClinicalVisitResponse[]>(
      visitsPath(grantId),
      params,
      signal,
    ),

  getVisit: (
    grantId: number,
    visitCode: string,
    signal?: AbortSignal,
  ) =>
    get<ClinicalVisitResponse>(
      visitPath(grantId, visitCode),
      undefined,
      signal,
    ),

  updateVisit: (
    grantId: number,
    visitCode: string,
    payload: UpdateVisitRequest,
    signal?: AbortSignal,
  ) =>
    patch<ClinicalVisitResponse>(
      visitPath(grantId, visitCode),
      payload,
      signal,
    ),

  cancelVisit: (
    grantId: number,
    visitCode: string,
    payload: CancelVisitRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalVisitResponse>(
      `${visitPath(grantId, visitCode)}/cancel`,
      payload,
      signal,
    ),


  // ========================================
  // VITAL SIGNS
  // ========================================

  createVitalSign: (
    grantId: number,
    visitCode: string,
    payload: CreateVitalSignRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalVitalSignResponse>(
      `${visitPath(grantId, visitCode)}/vital-signs`,
      payload,
      signal,
    ),

  getVitalSigns: (
    grantId: number,
    visitCode: string,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<ClinicalVitalSignResponse[]>(
      `${visitPath(grantId, visitCode)}/vital-signs`,
      params,
      signal,
    ),

  getVitalSign: (
    grantId: number,
    visitCode: string,
    vitalId: number,
    signal?: AbortSignal,
  ) =>
    get<ClinicalVitalSignResponse>(
      `${visitPath(grantId, visitCode)}/vital-signs/${validateId(vitalId)}`,
      undefined,
      signal,
    ),


  // ========================================
  // MEDICAL RECORDS
  // ========================================

  createMedicalRecord: (
    grantId: number,
    visitCode: string,
    payload: CreateMedicalRecordRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalMedicalRecordResponse>(
      `${visitPath(grantId, visitCode)}/medical-record`,
      payload,
      signal,
    ),

  getMedicalRecord: (
    grantId: number,
    visitCode: string,
    signal?: AbortSignal,
  ) =>
    get<ClinicalMedicalRecordResponse>(
      `${visitPath(grantId, visitCode)}/medical-record`,
      undefined,
      signal,
    ),

  updateMedicalRecord: (
    grantId: number,
    visitCode: string,
    payload: UpdateMedicalRecordRequest,
    signal?: AbortSignal,
  ) =>
    patch<ClinicalMedicalRecordResponse>(
      `${visitPath(grantId, visitCode)}/medical-record`,
      payload,
      signal,
    ),


  // ========================================
  // PRESCRIPTIONS
  // ========================================

  createPrescription: (
    grantId: number,
    visitCode: string,
    payload: CreatePrescriptionRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalPrescriptionResponse>(
      `${visitPath(grantId, visitCode)}/prescriptions`,
      payload,
      signal,
    ),

  getPrescriptions: (
    grantId: number,
    visitCode: string,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<ClinicalPrescriptionResponse[]>(
      `${visitPath(grantId, visitCode)}/prescriptions`,
      params,
      signal,
    ),

  getPrescription: (
    grantId: number,
    visitCode: string,
    prescriptionCode: string,
    signal?: AbortSignal,
  ) =>
    get<ClinicalPrescriptionResponse>(
      prescriptionPath(
        grantId,
        visitCode,
        prescriptionCode,
      ),
      undefined,
      signal,
    ),

  updatePrescription: (
    grantId: number,
    visitCode: string,
    prescriptionCode: string,
    payload: UpdatePrescriptionRequest,
    signal?: AbortSignal,
  ) =>
    patch<ClinicalPrescriptionResponse>(
      prescriptionPath(
        grantId,
        visitCode,
        prescriptionCode,
      ),
      payload,
      signal,
    ),

  issuePrescription: (
    grantId: number,
    visitCode: string,
    prescriptionCode: string,
    payload: IssuePrescriptionRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalPrescriptionResponse>(
      `${prescriptionPath(grantId, visitCode, prescriptionCode)}/issue`,
      payload,
      signal,
    ),

  cancelPrescription: (
    grantId: number,
    visitCode: string,
    prescriptionCode: string,
    payload: CancelPrescriptionRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalPrescriptionResponse>(
      `${prescriptionPath(grantId, visitCode, prescriptionCode)}/cancel`,
      payload,
      signal,
    ),


  // ========================================
  // LABORATORY INVESTIGATIONS
  // ========================================

  createLabOrder: (
    grantId: number,
    visitCode: string,
    payload: CreateLabOrderRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalLabReportResponse>(
      `${visitPath(grantId, visitCode)}/lab-reports`,
      payload,
      signal,
    ),

  getLabReports: (
    grantId: number,
    visitCode: string,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<ClinicalLabReportResponse[]>(
      `${visitPath(grantId, visitCode)}/lab-reports`,
      params,
      signal,
    ),

  getLabReport: (
    grantId: number,
    visitCode: string,
    reportCode: string,
    signal?: AbortSignal,
  ) =>
    get<ClinicalLabReportResponse>(
      labPath(grantId, visitCode, reportCode),
      undefined,
      signal,
    ),

  updateLabOrder: (
    grantId: number,
    visitCode: string,
    reportCode: string,
    payload: UpdateLabOrderRequest,
    signal?: AbortSignal,
  ) =>
    patch<ClinicalLabReportResponse>(
      labPath(grantId, visitCode, reportCode),
      payload,
      signal,
    ),

  collectLabSample: (
    grantId: number,
    visitCode: string,
    reportCode: string,
    payload: LabTransitionRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalLabReportResponse>(
      `${labPath(grantId, visitCode, reportCode)}/collect-sample`,
      payload,
      signal,
    ),

  processLabReport: (
    grantId: number,
    visitCode: string,
    reportCode: string,
    payload: LabTransitionRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalLabReportResponse>(
      `${labPath(grantId, visitCode, reportCode)}/process`,
      payload,
      signal,
    ),

  completeLabReport: (
    grantId: number,
    visitCode: string,
    reportCode: string,
    payload: CompleteLabReportRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalLabReportResponse>(
      `${labPath(grantId, visitCode, reportCode)}/complete`,
      payload,
      signal,
    ),

  cancelLabOrder: (
    grantId: number,
    visitCode: string,
    reportCode: string,
    payload: CancelLabOrderRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalLabReportResponse>(
      `${labPath(grantId, visitCode, reportCode)}/cancel`,
      payload,
      signal,
    ),


  // ========================================
  // FINALIZATION AND AMENDMENTS
  // ========================================

  finalizeMedicalRecord: (
    grantId: number,
    visitCode: string,
    payload: FinalizeMedicalRecordRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalMedicalRecordResponse>(
      `${visitPath(grantId, visitCode)}/medical-record/finalize`,
      payload,
      signal,
    ),

  amendMedicalRecord: (
    grantId: number,
    visitCode: string,
    payload: AmendMedicalRecordRequest,
    signal?: AbortSignal,
  ) =>
    post<ClinicalMedicalRecordResponse>(
      `${visitPath(grantId, visitCode)}/medical-record/amend`,
      payload,
      signal,
    ),

  completeVisit: (
    grantId: number,
    visitCode: string,
    signal?: AbortSignal,
  ) =>
    post<ClinicalVisitResponse>(
      `${visitPath(grantId, visitCode)}/complete`,
      undefined,
      signal,
    ),


  // ========================================
  // RECORD VERSION HISTORY
  // ========================================

  getRecordVersions: (
    grantId: number,
    visitCode: string,
    params: Pagination = {},
    signal?: AbortSignal,
  ) =>
    get<RecordVersionResponse[]>(
      `${visitPath(grantId, visitCode)}/medical-record/versions`,
      params,
      signal,
    ),

  getRecordVersion: (
    grantId: number,
    visitCode: string,
    versionNumber: number,
    signal?: AbortSignal,
  ) =>
    get<RecordVersionResponse>(
      `${visitPath(grantId, visitCode)}/medical-record/versions/${validateId(versionNumber)}`,
      undefined,
      signal,
    ),
}