
import {
  useCallback,
  useMemo,
  useState,
} from "react"

import type {
  ReactNode,
} from "react"

import {
  DoctorContext,
} from "@/context/doctor-context"

import {
  useAuth,
} from "@/context/auth-context"


export function DoctorProvider({
  children,
}: {
  children: ReactNode
}) {

  const {
    hospitals,
    session,
  } = useAuth()

  const [
    selectedHospitalId,
    setSelectedHospitalId,
  ] = useState<number | null>(
    null,
  )

  const authorizedHospitals = useMemo(
    () =>
      session.authenticated &&
      session.role === "doctor"
        ? hospitals
        : [],
    [
      hospitals,
      session.authenticated,
      session.role,
    ],
  )

  const selectedHospital =
    authorizedHospitals.find(
      (hospital) =>
        hospital.hospital_id ===
        selectedHospitalId,
    ) ?? null

  const hospitalId =
    selectedHospital?.hospital_id ??
    null

  const selectHospital = useCallback(
    (nextHospitalId: number | null) => {

      if (nextHospitalId === null) {
        setSelectedHospitalId(null)
        return
      }

      const isAuthorized =
        authorizedHospitals.some(
          (hospital) =>
            hospital.hospital_id ===
            nextHospitalId,
        )

      if (!isAuthorized) {
        setSelectedHospitalId(null)
        return
      }

      setSelectedHospitalId(
        nextHospitalId,
      )
    },
    [authorizedHospitals],
  )

  const value = useMemo(
    () => ({
      hospitals: authorizedHospitals,
      selectedHospital,
      hospitalId,
      selectHospital,
    }),
    [
      authorizedHospitals,
      selectedHospital,
      hospitalId,
      selectHospital,
    ],
  )

  return (
    <DoctorContext.Provider
      value={value}
    >
      {children}
    </DoctorContext.Provider>
  )
}
