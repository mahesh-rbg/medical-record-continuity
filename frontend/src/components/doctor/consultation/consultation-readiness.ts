import axios from "axios"

import { clinicalApi } from "@/api/clinical"

import type {
  ClinicalMedicalRecordResponse,
  ClinicalPrescriptionResponse,
  ClinicalLabReportResponse,
  ClinicalVisitResponse,
} from "@/types/clinical"

export interface ConsultationReadiness {
  visit: ClinicalVisitResponse
  record: ClinicalMedicalRecordResponse | null

  prescriptionCount: number
  draftPrescriptionCount: number
  issuedPrescriptionCount: number
  cancelledPrescriptionCount: number

  labReportCount: number
  pendingLabCount: number
  completedLabCount: number
  cancelledLabCount: number

  draftPrescriptionCodes: string[]
  pendingLabCodes: string[]

  diagnosisRecorded: boolean
  treatmentPlanRecorded: boolean

  canFinalize: boolean
  canComplete: boolean

  finalizationBlockers: string[]
  completionBlockers: string[]
}

const PAGE_SIZE = 50
const MAX_PAGES = 200

async function fetchAllPages<T>(
  fetchPage: (
    offset: number,
    limit: number,
  ) => Promise<T[]>,
  signal: AbortSignal,
): Promise<T[]> {

  const results: T[] = []

  for (let page = 0; page < MAX_PAGES; page++) {

    signal.throwIfAborted()

    const items = await fetchPage(
      page * PAGE_SIZE,
      PAGE_SIZE,
    )

    results.push(...items)

    if (items.length < PAGE_SIZE) {
      return results
    }
  }

  throw new Error(
    "Unable to verify all clinical records. " +
    "Consultation readiness could not be established.",
  )
}

async function fetchMedicalRecord(
  grantId: number,
  visitCode: string,
  signal: AbortSignal,
): Promise<ClinicalMedicalRecordResponse | null> {

  try {
    return await clinicalApi.getMedicalRecord(
      grantId,
      visitCode,
      signal,
    )
  } catch (error) {

    if (
      axios.isAxiosError(error) &&
      error.response?.status === 404
    ) {
      return null
    }

    throw error
  }
}

export async function getConsultationReadiness(
  grantId: number,
  visitCode: string,
  signal: AbortSignal,
): Promise<ConsultationReadiness> {

  const visit = await clinicalApi.getVisit(
    grantId,
    visitCode,
    signal,
  )

  if (visit.visit_code !== visitCode) {
    throw new Error(
      "Consultation identity verification failed.",
    )
  }

  if (visit.status === "cancelled") {
    throw new Error(
      "Cancelled consultations cannot be finalized.",
    )
  }

  const record = await fetchMedicalRecord(
    grantId,
    visitCode,
    signal,
  )

  const prescriptions =
    await fetchAllPages<ClinicalPrescriptionResponse>(
      (offset, limit) =>
        clinicalApi.getPrescriptions(
          grantId,
          visitCode,
          { offset, limit },
          signal,
        ),
      signal,
    )

  const labReports =
    await fetchAllPages<ClinicalLabReportResponse>(
      (offset, limit) =>
        clinicalApi.getLabReports(
          grantId,
          visitCode,
          { offset, limit },
          signal,
        ),
      signal,
    )

  signal.throwIfAborted()

  const draftPrescriptions = prescriptions.filter(
    (item) => item.status === "draft",
  )

  const issuedPrescriptions = prescriptions.filter(
    (item) => item.status === "issued",
  )

  const cancelledPrescriptions = prescriptions.filter(
    (item) => item.status === "cancelled",
  )

  const pendingLabs = labReports.filter(
    (item) =>
      item.status === "ordered" ||
      item.status === "sample_collected" ||
      item.status === "processing",
  )

  const completedLabs = labReports.filter(
    (item) => item.status === "completed",
  )

  const cancelledLabs = labReports.filter(
    (item) => item.status === "cancelled",
  )

  const diagnosisRecorded = Boolean(
    record?.final_diagnosis?.trim(),
  )

  const treatmentPlanRecorded = Boolean(
    record?.treatment_plan?.trim(),
  )

  const sharedBlockers: string[] = []

  if (visit.status !== "in_progress") {
    sharedBlockers.push(
      "The consultation is not in progress.",
    )
  }

  if (!record) {
    sharedBlockers.push(
      "Create a medical record first.",
    )
  }

  if (record?.is_archived) {
    sharedBlockers.push(
      "The medical record is archived.",
    )
  }

  if (record && !diagnosisRecorded) {
    sharedBlockers.push(
      "Final diagnosis is required.",
    )
  }

  if (record && !treatmentPlanRecorded) {
    sharedBlockers.push(
      "Treatment plan is required.",
    )
  }

  if (draftPrescriptions.length > 0) {
    sharedBlockers.push(
      `${draftPrescriptions.length} draft prescription(s) ` +
      "must be issued or cancelled.",
    )
  }

  const finalizationBlockers = [
    ...sharedBlockers,
  ]

  if (record && record.status !== "draft") {
    finalizationBlockers.push(
      "The medical record is already finalized.",
    )
  }

  const completionBlockers = [
    ...sharedBlockers,
  ]

  if (
    record &&
    record.status !== "finalized" &&
    record.status !== "amended"
  ) {
    completionBlockers.push(
      "Finalize the medical record before completing the consultation.",
    )
  }

  return {
    visit,
    record,

    prescriptionCount: prescriptions.length,
    draftPrescriptionCount: draftPrescriptions.length,
    issuedPrescriptionCount: issuedPrescriptions.length,
    cancelledPrescriptionCount:
      cancelledPrescriptions.length,

    labReportCount: labReports.length,
    pendingLabCount: pendingLabs.length,
    completedLabCount: completedLabs.length,
    cancelledLabCount: cancelledLabs.length,

    draftPrescriptionCodes:
      draftPrescriptions.map(
        (item) => item.prescription_code,
      ),

    pendingLabCodes:
      pendingLabs.map(
        (item) => item.report_code,
      ),

    diagnosisRecorded,
    treatmentPlanRecorded,

    canFinalize:
      finalizationBlockers.length === 0,

    canComplete:
      completionBlockers.length === 0,

    finalizationBlockers,
    completionBlockers,
  }
}
