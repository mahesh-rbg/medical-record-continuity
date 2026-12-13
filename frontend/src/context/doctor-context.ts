
import {
  createContext,
  useContext,
} from "react"

import type {
  HospitalAffiliation,
} from "@/types/auth"


export interface DoctorContextValue {

  hospitals: HospitalAffiliation[]

  selectedHospital: HospitalAffiliation | null

  hospitalId: number | null

  selectHospital: (
    hospitalId: number | null,
  ) => void
}


export const DoctorContext =
  createContext<DoctorContextValue | null>(
    null,
  )


export function useDoctor(): DoctorContextValue {

  const context = useContext(
    DoctorContext,
  )

  if (!context) {
    throw new Error(
      "useDoctor must be used within DoctorProvider.",
    )
  }

  return context
}
